import asyncio

import httpx
import pytest

from app.ingestion.config import LegalReview, ScrapeSettings, SourceConfig
from app.ingestion.http import DownloadTooLargeError, PoliteHttpClient, RobotsDeniedError


def make_config(*, max_download_bytes: int = 100_000, respect_robots: bool = True) -> SourceConfig:
    return SourceConfig(
        key="demo",
        name="Demo",
        scope="central",
        base_url="https://example.gov.in/",
        enabled=True,
        respect_robots_txt=respect_robots,
        robots_fail_closed=True,
        legal_review=LegalReview(
            status="approved",
            robots_url="https://example.gov.in/robots.txt",
        ),
        scrape=ScrapeSettings(
            connector="generic_html",
            listing_url="https://example.gov.in/jobs",
            item_selector="article",
            request_delay_seconds=0.25,
            max_retries=0,
            max_download_bytes=max_download_bytes,
        ),
    )


def test_robots_denial_stops_target_request() -> None:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /jobs\n")
        return httpx.Response(200, text="should not be fetched")

    async def run() -> None:
        async with PoliteHttpClient(
            make_config(),
            user_agent="SarkariCopilot/0.2",
            transport=httpx.MockTransport(handler),
        ) as client:
            with pytest.raises(RobotsDeniedError):
                await client.get("https://example.gov.in/jobs")

    asyncio.run(run())
    assert requested == ["https://example.gov.in/robots.txt"]


def test_streaming_size_limit_stops_oversized_response() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"x" * 150_000)

    async def run() -> None:
        async with PoliteHttpClient(
            make_config(max_download_bytes=100_000, respect_robots=False),
            user_agent="SarkariCopilot/0.2",
            transport=httpx.MockTransport(handler),
        ) as client:
            with pytest.raises(DownloadTooLargeError):
                await client.get("https://example.gov.in/jobs")

    asyncio.run(run())


def test_redirect_is_blocked_before_contacting_unapproved_host() -> None:
    requested: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requested.append(str(request.url))
        return httpx.Response(302, headers={"Location": "https://evil.example/file.pdf"})

    async def run() -> None:
        async with PoliteHttpClient(
            make_config(respect_robots=False),
            user_agent="SarkariCopilot/0.2",
            transport=httpx.MockTransport(handler),
        ) as client:
            from app.ingestion.http import HostNotAllowedError

            with pytest.raises(HostNotAllowedError):
                await client.get("https://example.gov.in/jobs")

    asyncio.run(run())
    assert requested == ["https://example.gov.in/jobs"]
