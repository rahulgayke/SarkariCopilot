from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.ingestion.config import SourceConfig


@dataclass(slots=True)
class DiscoveredNotification:
    external_id: str | None
    title: str
    detail_url: str
    document_url: str | None = None


class BaseScraper(ABC):
    def __init__(self, config: SourceConfig) -> None:
        if not config.enabled or config.legal_review.status != "approved":
            raise RuntimeError(
                f"Source {config.key!r} cannot run until enabled and legal_review.status='approved'"
            )
        self.config = config

    @abstractmethod
    async def discover(self) -> list[DiscoveredNotification]:
        """Discover notification records from a public listing page."""
        raise NotImplementedError
