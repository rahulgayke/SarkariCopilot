import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from app.ingestion.base import DiscoveredNotification
from app.ingestion.config import SourceConfig

_SIZE_SUFFIX_RE = re.compile(r"\s*\(?\s*\d+(?:\.\d+)?\s*(?:KB|MB|GB)\s*\)?\s*$", re.I)
_UPSC_AD_RE = re.compile(
    r"Advertisement\s+No\.?\s*(?P<number>\d+)\s*[-/]\s*(?P<year>\d{4})(?P<special>\s*\(Special\))?",
    re.I,
)


def _clean_text(value: str) -> str:
    return " ".join(value.split()).strip()


def _absolute(base_url: str, href: str | None) -> str | None:
    return urljoin(base_url, href) if href else None


def _extract_href(node: Tag | None) -> str | None:
    if node is None:
        return None
    if node.name == "a":
        href = node.get("href")
        return str(href) if href else None
    anchor = node.find("a", href=True)
    return str(anchor.get("href")) if anchor else None


class GenericHtmlListingParser:
    def __init__(self, config: SourceConfig) -> None:
        self.config = config

    def parse(self, html: bytes | str, *, page_url: str) -> tuple[list[DiscoveredNotification], str | None]:
        settings = self.config.scrape
        if not settings.item_selector:
            raise ValueError(f"Source {self.config.key!r} requires scrape.item_selector")
        soup = BeautifulSoup(html, "html.parser")
        scope: Tag | BeautifulSoup = soup
        if settings.listing_selector:
            selected = soup.select_one(settings.listing_selector)
            if not selected:
                raise ValueError(f"listing_selector did not match: {settings.listing_selector}")
            scope = selected

        external_re = re.compile(settings.external_id_regex, re.I) if settings.external_id_regex else None
        items: list[DiscoveredNotification] = []
        for item in scope.select(settings.item_selector):
            title_node = item.select_one(settings.title_selector) if settings.title_selector else item
            title = _clean_text(title_node.get_text(" ", strip=True) if title_node else "")
            if not title:
                continue

            detail_node = (
                item.select_one(settings.detail_link_selector) if settings.detail_link_selector else None
            )
            document_node = (
                item.select_one(settings.document_link_selector) if settings.document_link_selector else None
            )
            detail_url = _absolute(page_url, _extract_href(detail_node)) or page_url
            document_url = _absolute(page_url, _extract_href(document_node))
            external_id = None
            if external_re:
                match = external_re.search(title)
                if match:
                    external_id = match.groupdict().get("id") or match.group(0)

            items.append(
                DiscoveredNotification(
                    external_id=external_id,
                    title=title,
                    detail_url=detail_url,
                    document_url=document_url,
                )
            )

        next_url = None
        if settings.pagination_selector:
            next_node = soup.select_one(settings.pagination_selector)
            next_url = _absolute(page_url, _extract_href(next_node))
        return items, next_url


class UpscRecruitmentParser:
    """Parser for UPSC's recruitment advertisement page.

    The current page renders each advertisement title beside a direct PDF link. The
    parser intentionally keys off the human-visible 'Advertisement No.' text instead
    of Drupal-generated CSS classes so small theme changes do not break ingestion.
    """

    def parse(self, html: bytes | str, *, page_url: str) -> list[DiscoveredNotification]:
        soup = BeautifulSoup(html, "html.parser")
        seen_urls: set[str] = set()
        results: list[DiscoveredNotification] = []

        for anchor in soup.find_all("a", href=True):
            href = str(anchor.get("href"))
            document_url = urljoin(page_url, href)
            path = document_url.split("?", 1)[0].lower()
            if not path.endswith(".pdf"):
                continue

            container: Tag | None = anchor
            title = ""
            for _ in range(6):
                if container is None:
                    break
                candidate = _clean_text(container.get_text(" ", strip=True))
                if _UPSC_AD_RE.search(candidate):
                    title = candidate
                    break
                container = container.parent if isinstance(container.parent, Tag) else None
            if not title:
                continue

            # Remove the link's file-size label from the end of the surrounding text.
            title = _SIZE_SUFFIX_RE.sub("", title)
            match = _UPSC_AD_RE.search(title)
            if not match:
                continue
            # Limit title to the advertisement phrase if navigation text leaked from a broad container.
            title_match = re.search(
                r"Advertisement\s+No\.?\s*\d+\s*[-/]\s*\d{4}(?:\s*\(Special\))?",
                title,
                re.I,
            )
            if title_match:
                title = _clean_text(title_match.group(0))

            if document_url in seen_urls:
                continue
            seen_urls.add(document_url)
            number = match.group("number")
            year = match.group("year")
            special = "-special" if match.group("special") else ""
            results.append(
                DiscoveredNotification(
                    external_id=f"{int(number):02d}/{year}{special}",
                    title=title,
                    detail_url=page_url,
                    document_url=document_url,
                    metadata={"document_anchor_text": _clean_text(anchor.get_text(" ", strip=True))},
                )
            )

        return results
