import json
import mimetypes
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlparse


@dataclass(slots=True)
class ArchivedArtifact:
    sha256: str
    relative_path: str
    content_type: str
    size_bytes: int
    sidecar_relative_path: str


class LocalArtifactStore:
    """Immutable content-addressed raw storage with provenance sidecars."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _safe_key(value: str) -> str:
        return re.sub(r"[^a-zA-Z0-9_.-]+", "-", value).strip("-") or "source"

    @staticmethod
    def _extension(url: str, content_type: str) -> str:
        content_type = content_type.split(";", 1)[0].strip().lower()
        preferred = {
            "text/html": ".html",
            "application/pdf": ".pdf",
            "application/json": ".json",
            "text/plain": ".txt",
        }.get(content_type)
        if preferred:
            return preferred
        suffix = Path(urlparse(url).path).suffix
        if 1 <= len(suffix) <= 10:
            return suffix.lower()
        return mimetypes.guess_extension(content_type) or ".bin"

    def archive(
        self,
        *,
        source_key: str,
        url: str,
        content: bytes,
        content_type: str,
        headers: dict[str, str] | None = None,
        fetched_at: datetime | None = None,
    ) -> ArchivedArtifact:
        fetched_at = fetched_at or datetime.now(UTC)
        digest = sha256(content).hexdigest()
        extension = self._extension(url, content_type)
        folder = (
            self.root
            / self._safe_key(source_key)
            / f"{fetched_at:%Y}"
            / f"{fetched_at:%m}"
            / f"{fetched_at:%d}"
        )
        folder.mkdir(parents=True, exist_ok=True)
        artifact_path = folder / f"{digest}{extension}"
        url_digest = sha256(url.encode("utf-8")).hexdigest()[:12]
        sidecar_path = folder / f"{digest}.{url_digest}.metadata.json"

        if not artifact_path.exists():
            temp_path = artifact_path.with_suffix(artifact_path.suffix + ".tmp")
            temp_path.write_bytes(content)
            os.replace(temp_path, artifact_path)

        if not sidecar_path.exists():
            safe_headers = {
                key.lower(): value
                for key, value in (headers or {}).items()
                if key.lower() in {"content-type", "content-length", "etag", "last-modified"}
            }
            metadata = {
                "source_key": source_key,
                "url": url,
                "sha256": digest,
                "content_type": content_type,
                "size_bytes": len(content),
                "fetched_at": fetched_at.isoformat(),
                "headers": safe_headers,
            }
            temp_sidecar = sidecar_path.with_suffix(sidecar_path.suffix + ".tmp")
            temp_sidecar.write_text(json.dumps(metadata, indent=2, sort_keys=True), encoding="utf-8")
            os.replace(temp_sidecar, sidecar_path)

        return ArchivedArtifact(
            sha256=digest,
            relative_path=str(artifact_path.relative_to(self.root)),
            content_type=content_type,
            size_bytes=len(content),
            sidecar_relative_path=str(sidecar_path.relative_to(self.root)),
        )
