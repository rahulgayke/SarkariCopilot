import pytest

from app.ingestion.config import LegalReview, ScrapeSettings, SourceConfig
from app.ingestion.http import HostNotAllowedError, PoliteHttpClient
from app.ingestion.scrapers import create_scraper


def source_config(*, enabled: bool = True, review: str = "approved") -> SourceConfig:
    return SourceConfig(
        key="example",
        name="Example",
        scope="central",
        base_url="https://example.gov.in/",
        enabled=enabled,
        legal_review=LegalReview(status=review, robots_url="https://example.gov.in/robots.txt"),
        scrape=ScrapeSettings(
            connector="generic_html",
            listing_url="https://example.gov.in/jobs",
            item_selector="article",
        ),
    )


def test_base_scraper_blocks_unapproved_source() -> None:
    config = source_config(enabled=False, review="pending")
    client = PoliteHttpClient(config, user_agent="test")
    with pytest.raises(RuntimeError, match="cannot run"):
        create_scraper(config, client)


def test_http_client_rejects_off_domain_urls() -> None:
    config = source_config()
    client = PoliteHttpClient(config, user_agent="test")
    with pytest.raises(HostNotAllowedError):
        client._assert_allowed_host("https://evil.example/download.pdf")
