import uuid
from datetime import UTC, datetime

from sqlalchemy import desc, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.ingestion import IngestionItem, IngestionRun, RawArtifact
from app.db.models.source import Source
from app.ingestion.base import DiscoveredNotification, canonicalize_url
from app.ingestion.storage import ArchivedArtifact


class IngestionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_source(self, key: str) -> Source:
        source = await self.db.scalar(select(Source).where(Source.key == key))
        if source is None:
            raise KeyError(f"Source {key!r} is not seeded. Run: python -m app.db.seed")
        return source

    async def create_run(self, source_id: uuid.UUID) -> IngestionRun:
        run = IngestionRun(source_id=source_id, status="running")
        self.db.add(run)
        await self.db.commit()
        await self.db.refresh(run)
        return run

    async def finish_run(
        self,
        run: IngestionRun,
        *,
        status: str,
        discovered_count: int,
        new_count: int,
        updated_count: int,
        downloaded_count: int,
        skipped_count: int,
        errors: list[dict],
    ) -> None:
        run.status = status
        run.finished_at = datetime.now(UTC)
        run.discovered_count = discovered_count
        run.new_count = new_count
        run.updated_count = updated_count
        run.downloaded_count = downloaded_count
        run.skipped_count = skipped_count
        run.error_count = len(errors)
        run.error_summary = errors[:100]
        await self.db.commit()

    async def latest_artifact(self, source_id: uuid.UUID, url: str) -> RawArtifact | None:
        return await self.db.scalar(
            select(RawArtifact)
            .where(
                RawArtifact.source_id == source_id,
                RawArtifact.canonical_url == canonicalize_url(url),
            )
            .order_by(desc(RawArtifact.fetched_at))
            .limit(1)
        )

    async def save_artifact(
        self,
        *,
        source_id: uuid.UUID,
        run_id: uuid.UUID,
        kind: str,
        url: str,
        archived: ArchivedArtifact,
        headers: dict[str, str],
        metadata: dict | None = None,
    ) -> RawArtifact:
        canonical_url = canonicalize_url(url)
        statement = (
            insert(RawArtifact)
            .values(
                source_id=source_id,
                ingestion_run_id=run_id,
                artifact_kind=kind,
                canonical_url=canonical_url,
                content_sha256=archived.sha256,
                content_type=archived.content_type,
                size_bytes=archived.size_bytes,
                storage_path=archived.relative_path,
                sidecar_path=archived.sidecar_relative_path,
                http_etag=headers.get("etag"),
                http_last_modified=headers.get("last-modified"),
                metadata_json=metadata or {},
            )
            .on_conflict_do_nothing(
                constraint="uq_raw_artifact_source_url_hash"
            )
            .returning(RawArtifact.id)
        )
        artifact_id = await self.db.scalar(statement)
        if artifact_id is None:
            artifact_id = await self.db.scalar(
                select(RawArtifact.id).where(
                    RawArtifact.source_id == source_id,
                    RawArtifact.canonical_url == canonical_url,
                    RawArtifact.content_sha256 == archived.sha256,
                )
            )
        await self.db.commit()
        assert artifact_id is not None
        artifact = await self.db.get(RawArtifact, artifact_id)
        assert artifact is not None
        return artifact

    async def upsert_item(
        self, source_id: uuid.UUID, item: DiscoveredNotification
    ) -> tuple[IngestionItem, bool]:
        existing = await self.db.scalar(
            select(IngestionItem).where(
                IngestionItem.source_id == source_id,
                IngestionItem.discovery_hash == item.discovery_hash,
            )
        )
        now = datetime.now(UTC)
        if existing is not None:
            existing.external_id = item.external_id
            existing.title = item.title
            existing.detail_url = canonicalize_url(item.detail_url)
            existing.document_url = canonicalize_url(item.document_url) if item.document_url else None
            existing.published_at_text = item.published_at_text
            existing.metadata_json = item.metadata
            existing.last_seen_at = now
            await self.db.commit()
            await self.db.refresh(existing)
            return existing, False

        created = IngestionItem(
            source_id=source_id,
            external_id=item.external_id,
            title=item.title,
            detail_url=canonicalize_url(item.detail_url),
            document_url=canonicalize_url(item.document_url) if item.document_url else None,
            discovery_hash=item.discovery_hash,
            published_at_text=item.published_at_text,
            metadata_json=item.metadata,
            first_seen_at=now,
            last_seen_at=now,
        )
        self.db.add(created)
        await self.db.commit()
        await self.db.refresh(created)
        return created, True

    async def attach_artifact(
        self, item: IngestionItem, *, artifact: RawArtifact, kind: str
    ) -> None:
        if kind == "document":
            item.raw_document_artifact_id = artifact.id
        elif kind == "detail":
            item.raw_detail_artifact_id = artifact.id
        else:
            raise ValueError(f"Unsupported item artifact kind: {kind}")
        await self.db.commit()
