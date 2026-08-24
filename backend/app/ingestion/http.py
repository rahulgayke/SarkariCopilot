import asyncio
import random
import time
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

from app.ingestion.config import SourceConfig

_RETRY_STATUSES = {429, 500, 502, 503, 504}
_REDIRECT_STATUSES = {301, 302, 303, 307, 308}
_MAX_REDIRECTS = 5


class HostNotAllowedError(RuntimeError):
    pass


class RobotsDeniedError(RuntimeError):
    pass


class DownloadTooLargeError(RuntimeError):
    pass


class PoliteHttpClient:
    """Async HTTP client with source allow-listing, rate limiting and retry/backoff."""

    def __init__(
        self,
        config: SourceConfig,
        *,
        user_agent: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config
        self.user_agent = user_agent
        self._semaphore = asyncio.Semaphore(config.scrape.max_concurrency)
        self._rate_lock = asyncio.Lock()
        self._last_request_at = 0.0
        self._client = httpx.AsyncClient(
            headers={"User-Agent": user_agent, "Accept": "text/html,application/pdf;q=0.9,*/*;q=0.8"},
            timeout=config.scrape.request_timeout_seconds,
            follow_redirects=False,
            transport=transport,
        )
        self._robots_parser: RobotFileParser | None = None
        self._robots_checked = False

    async def __aenter__(self) -> "PoliteHttpClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:  # type: ignore[no-untyped-def]
        await self.aclose()

    async def aclose(self) -> None:
        await self._client.aclose()

    def _assert_allowed_host(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            raise HostNotAllowedError(f"Unsupported URL scheme for {url}")
        host = (parsed.hostname or "").lower()
        if host not in self.config.allowed_hosts:
            raise HostNotAllowedError(
                f"Host {host!r} is not in source {self.config.key!r} "
                f"allowed_hosts={self.config.allowed_hosts}"
            )

    async def _respect_delay(self) -> None:
        async with self._rate_lock:
            now = time.monotonic()
            elapsed = now - self._last_request_at
            wait_for = self.config.scrape.request_delay_seconds - elapsed
            if wait_for > 0:
                await asyncio.sleep(wait_for)
            self._last_request_at = time.monotonic()

    @staticmethod
    def _retry_after_seconds(response: httpx.Response) -> float | None:
        value = response.headers.get("retry-after")
        if not value:
            return None
        try:
            return max(0.0, min(float(value), 120.0))
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(value)
                return max(0.0, min(retry_at.timestamp() - time.time(), 120.0))
            except (TypeError, ValueError):
                return None

    def _validate_content_length(self, response: httpx.Response) -> None:
        limit = self.config.scrape.max_download_bytes
        content_length = response.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > limit:
                    raise DownloadTooLargeError(
                        f"Refusing {response.url}: Content-Length {content_length} exceeds {limit} bytes"
                    )
            except ValueError:
                pass

    async def _request_without_robots(
        self, url: str, *, headers: dict[str, str] | None = None
    ) -> httpx.Response:
        self._assert_allowed_host(url)
        last_error: Exception | None = None

        for attempt in range(self.config.scrape.max_retries + 1):
            retry_after: float | None = None
            current_url = url
            try:
                for redirect_number in range(_MAX_REDIRECTS + 1):
                    self._assert_allowed_host(current_url)
                    async with self._semaphore:
                        await self._respect_delay()
                        async with self._client.stream("GET", current_url, headers=headers) as streamed:
                            if streamed.status_code in _REDIRECT_STATUSES:
                                location = streamed.headers.get("location")
                                if not location:
                                    streamed.raise_for_status()
                                redirected_url = urljoin(str(streamed.url), location)
                                # Validate BEFORE sending the redirected request.
                                self._assert_allowed_host(redirected_url)
                                if redirect_number >= _MAX_REDIRECTS:
                                    raise httpx.TooManyRedirects(
                                        f"More than {_MAX_REDIRECTS} redirects for {url}",
                                        request=streamed.request,
                                    )
                                current_url = redirected_url
                                continue

                            if streamed.status_code in _RETRY_STATUSES:
                                retry_after = self._retry_after_seconds(streamed)
                                last_error = httpx.HTTPStatusError(
                                    f"Retryable HTTP {streamed.status_code}",
                                    request=streamed.request,
                                    response=streamed,
                                )
                                break

                            if streamed.status_code == 304:
                                return httpx.Response(
                                    status_code=304,
                                    headers=streamed.headers,
                                    request=streamed.request,
                                )

                            streamed.raise_for_status()
                            self._validate_content_length(streamed)
                            content = bytearray()
                            async for chunk in streamed.aiter_bytes():
                                content.extend(chunk)
                                if len(content) > self.config.scrape.max_download_bytes:
                                    raise DownloadTooLargeError(
                                        f"Refusing {streamed.url}: downloaded more than "
                                        f"{self.config.scrape.max_download_bytes} bytes"
                                    )
                            return httpx.Response(
                                status_code=streamed.status_code,
                                headers=streamed.headers,
                                content=bytes(content),
                                request=streamed.request,
                            )
                else:  # pragma: no cover - loop always returns/raises/breaks before this
                    raise httpx.TooManyRedirects(f"Too many redirects for {url}")
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = exc
                retry_after = None

            if attempt >= self.config.scrape.max_retries:
                break
            delay = retry_after if retry_after is not None else min(2**attempt + random.random(), 30.0)
            await asyncio.sleep(delay)

        assert last_error is not None
        raise last_error

    async def ensure_robots_allowed(self, target_url: str) -> None:
        if not self.config.respect_robots_txt:
            return
        if not self._robots_checked:
            robots_url = self.config.legal_review.robots_url
            if not robots_url:
                if self.config.robots_fail_closed:
                    raise RobotsDeniedError("robots.txt URL is required when robots_fail_closed=true")
                self._robots_checked = True
                return
            try:
                response = await self._request_without_robots(str(robots_url))
                parser = RobotFileParser()
                parser.set_url(str(robots_url))
                parser.parse(response.text.splitlines())
                self._robots_parser = parser
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    # Standard crawler behavior: an absent robots file contains no restrictions.
                    self._robots_parser = RobotFileParser()
                    self._robots_parser.parse([])
                elif self.config.robots_fail_closed:
                    raise RobotsDeniedError(
                        f"Could not read robots.txt: HTTP {exc.response.status_code}"
                    ) from exc
            except (httpx.HTTPError, DownloadTooLargeError) as exc:
                if self.config.robots_fail_closed:
                    raise RobotsDeniedError(f"Could not read robots.txt: {exc}") from exc
            self._robots_checked = True

        robots_agent = self.user_agent.split("/", 1)[0].strip() or "SarkariCopilot"
        if self._robots_parser and not self._robots_parser.can_fetch(robots_agent, target_url):
            raise RobotsDeniedError(f"robots.txt disallows {target_url} for {robots_agent}")

    async def get(self, url: str, *, headers: dict[str, str] | None = None) -> httpx.Response:
        self._assert_allowed_host(url)
        await self.ensure_robots_allowed(url)
        return await self._request_without_robots(url, headers=headers)
