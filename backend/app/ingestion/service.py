from dataclasses import asdict, dataclass
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.ingestion.base import FetchedPage, canonicalize_url
from app.ingestion.config import load_source_config
from app.ingestion.http import PoliteHttpClient
from app.ingestion.repository import IngestionRepository
from app.ingestion.scrapers import create_scraper
from app.ingestion.storage import LocalArtifactStore


@dataclass(slots=True)
class IngestionSummary:
    run_id: str
    source: str
    status: str
    discovered: int
    new: int
    updated: int
    downloaded: int
    skipped: int
    errors: list[dict]

    def as_dict(self) -> dict:
        return asdict(self)


class IngestionService:
    def __init__(self, db: AsyncSession, *, storage_root: Path | None = None) -> None:
        self.repo = IngestionRepository(db)
        self.storage = LocalArtifactStore(storage_root or settings.raw_storage_dir)

    async def _archive_page(
        self, source_id, run_id, source_key: str, page: FetchedPage
    ):  # type: ignore[no-untyped-def]
        archived = self.storage.archive(
            source_key=source_key,
            url=page.url,
            content=page.content,
            content_type=page.content_type,
            headers=page.headers,
        )
        return await self.repo.save_artifact(
            source_id=source_id,
            run_id=run_id,
            kind="listing",
            url=page.url,
            archived=archived,
            headers={k.lower(): v for k, v in page.headers.items()},
        )

    async def run(
        self,
        source_key: str,
        *,
        download_documents: bool = True,
        limit: int | None = None,
    ) -> IngestionSummary:
        config = load_source_config(settings.source_config_dir, source_key)
        source = await self.repo.get_source(source_key)
        run = await self.repo.create_run(source.id)
        errors: list[dict] = []
        new_count = updated_count = downloaded_count = skipped_count = 0
        discovered_count = 0

        try:
            if not source.enabled or source.legal_review_status != "approved":
                raise RuntimeError(
                    f"Database source {source_key!r} is not enabled/approved; update the YAML review "
                    "and run python -m app.db.seed before ingestion"
                )
            async with PoliteHttpClient(config, user_agent=settings.scraper_user_agent) as client:
                scraper = create_scraper(config, client)
                batch = await scraper.discover()
                items = batch.items[:limit] if limit else batch.items
                discovered_count = len(items)

                for page in batch.pages:
                    await self._archive_page(source.id, run.id, source_key, page)

                for discovered in items:
                    db_item, created = await self.repo.upsert_item(source.id, discovered)
                    if created:
                        new_count += 1
                    else:
                        updated_count += 1

                    if not download_documents or not discovered.document_url:
                        skipped_count += 1
                        continue

                    try:
                        previous = await self.repo.latest_artifact(source.id, discovered.document_url)
                        conditional_headers: dict[str, str] = {}
                        if previous and previous.http_etag:
                            conditional_headers["If-None-Match"] = previous.http_etag
                        if previous and previous.http_last_modified:
                            conditional_headers["If-Modified-Since"] = previous.http_last_modified

                        response = await client.get(
                            discovered.document_url,
                            headers=conditional_headers or None,
                        )
                        if response.status_code == 304:
                            skipped_count += 1
                            continue

                        content_type = response.headers.get("content-type", "application/octet-stream")
                        archived = self.storage.archive(
                            source_key=source_key,
                            url=str(response.url),
                            content=response.content,
                            content_type=content_type,
                            headers=dict(response.headers),
                        )
                        artifact = await self.repo.save_artifact(
                            source_id=source.id,
                            run_id=run.id,
                            kind="document",
                            url=str(response.url),
                            archived=archived,
                            headers={k.lower(): v for k, v in response.headers.items()},
                            metadata={"discovery_hash": discovered.discovery_hash},
                        )
                        await self.repo.attach_artifact(db_item, artifact=artifact, kind="document")
                        downloaded_count += 1
                    except Exception as exc:  # isolate one bad document so the source run can continue
                        errors.append(
                            {
                                "stage": "document_download",
                                "url": canonicalize_url(discovered.document_url),
                                "error": str(exc)[:1000],
                            }
                        )

            status = "completed_with_errors" if errors else "completed"
        except Exception as exc:
            errors.append({"stage": "discovery", "error": str(exc)[:1000]})
            status = "failed"

        await self.repo.finish_run(
            run,
            status=status,
            discovered_count=discovered_count,
            new_count=new_count,
            updated_count=updated_count,
            downloaded_count=downloaded_count,
            skipped_count=skipped_count,
            errors=errors,
        )
        # Keep source health timestamp consistent with a completed run only.
        if status in {"completed", "completed_with_errors"}:
            source.last_scraped_at = run.finished_at
            await self.repo.db.commit()

        return IngestionSummary(
            run_id=str(run.id),
            source=source_key,
            status=status,
            discovered=discovered_count,
            new=new_count,
            updated=updated_count,
            downloaded=downloaded_count,
            skipped=skipped_count,
            errors=errors,
        )
