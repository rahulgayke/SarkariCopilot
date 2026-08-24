from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from hashlib import sha256
from urllib.parse import urlsplit, urlunsplit

from app.ingestion.config import SourceConfig


def canonicalize_url(url: str) -> str:
    parts = urlsplit(url)
    # Fragments are never relevant for the underlying government document.
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, parts.query, ""))


@dataclass(slots=True)
class FetchedPage:
    url: str
    content: bytes
    content_type: str
    headers: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class DiscoveredNotification:
    external_id: str | None
    title: str
    detail_url: str
    document_url: str | None = None
    published_at_text: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)

    @property
    def discovery_hash(self) -> str:
        stable_key = self.external_id or self.document_url or self.detail_url
        payload = canonicalize_url(stable_key) if "://" in stable_key else stable_key.strip().lower()
        return sha256(payload.encode("utf-8")).hexdigest()


@dataclass(slots=True)
class DiscoveryBatch:
    items: list[DiscoveredNotification]
    pages: list[FetchedPage]


class BaseScraper(ABC):
    def __init__(self, config: SourceConfig) -> None:
        if not config.enabled or config.legal_review.status != "approved":
            raise RuntimeError(
                f"Source {config.key!r} cannot run until enabled and legal_review.status='approved'"
            )
        if not config.scrape.listing_url:
            raise RuntimeError(f"Source {config.key!r} does not define scrape.listing_url")
        self.config = config

    @abstractmethod
    async def discover(self) -> DiscoveryBatch:
        """Discover public notification records and return the raw listing pages used."""
        raise NotImplementedError
