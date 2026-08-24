from app.ingestion.base import BaseScraper, DiscoveryBatch, FetchedPage
from app.ingestion.config import SourceConfig
from app.ingestion.http import PoliteHttpClient
from app.ingestion.parsers import GenericHtmlListingParser, UpscRecruitmentParser


def _snapshot(response) -> FetchedPage:  # type: ignore[no-untyped-def]
    return FetchedPage(
        url=str(response.url),
        content=response.content,
        content_type=response.headers.get("content-type", "application/octet-stream"),
        headers=dict(response.headers),
    )


class GenericHtmlScraper(BaseScraper):
    def __init__(self, config: SourceConfig, client: PoliteHttpClient) -> None:
        super().__init__(config)
        self.client = client
        self.parser = GenericHtmlListingParser(config)

    async def discover(self) -> DiscoveryBatch:
        assert self.config.scrape.listing_url is not None
        current_url: str | None = str(self.config.scrape.listing_url)
        pages: list[FetchedPage] = []
        items_by_hash = {}

        for _ in range(self.config.scrape.max_pages):
            if not current_url:
                break
            response = await self.client.get(current_url)
            pages.append(_snapshot(response))
            parsed_items, next_url = self.parser.parse(response.content, page_url=str(response.url))
            for item in parsed_items:
                items_by_hash[item.discovery_hash] = item
                if len(items_by_hash) >= self.config.scrape.max_items_per_run:
                    current_url = None
                    break
            else:
                current_url = next_url
                continue
            break

        return DiscoveryBatch(items=list(items_by_hash.values()), pages=pages)


class UpscRecruitmentScraper(BaseScraper):
    def __init__(self, config: SourceConfig, client: PoliteHttpClient) -> None:
        super().__init__(config)
        self.client = client
        self.parser = UpscRecruitmentParser()

    async def discover(self) -> DiscoveryBatch:
        assert self.config.scrape.listing_url is not None
        response = await self.client.get(str(self.config.scrape.listing_url))
        items = self.parser.parse(response.content, page_url=str(response.url))
        return DiscoveryBatch(
            items=items[: self.config.scrape.max_items_per_run],
            pages=[_snapshot(response)],
        )


def create_scraper(config: SourceConfig, client: PoliteHttpClient) -> BaseScraper:
    if config.scrape.connector == "upsc_recruitment":
        return UpscRecruitmentScraper(config, client)
    if config.scrape.connector == "generic_html":
        return GenericHtmlScraper(config, client)
    raise ValueError(f"Unsupported connector: {config.scrape.connector}")
