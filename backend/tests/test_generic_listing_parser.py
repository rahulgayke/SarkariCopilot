from app.ingestion.config import LegalReview, ScrapeSettings, SourceConfig
from app.ingestion.parsers import GenericHtmlListingParser


def test_generic_listing_parser_uses_yaml_style_selectors() -> None:
    config = SourceConfig(
        key="demo",
        name="Demo",
        scope="central",
        base_url="https://jobs.example.gov.in/",
        enabled=True,
        legal_review=LegalReview(status="approved"),
        scrape=ScrapeSettings(
            connector="generic_html",
            listing_url="https://jobs.example.gov.in/jobs",
            item_selector="tr.job",
            title_selector="td.title",
            document_link_selector="a.pdf",
            external_id_regex=r"(?P<id>ADV-\d+)",
            pagination_selector="a.next",
        ),
    )
    html = b"""
    <table><tr class='job'><td class='title'>ADV-42 Engineer</td>
    <td><a class='pdf' href='/docs/42.pdf'>PDF</a></td></tr></table>
    <a class='next' href='/jobs?page=2'>Next</a>
    """
    items, next_url = GenericHtmlListingParser(config).parse(
        html, page_url="https://jobs.example.gov.in/jobs"
    )
    assert len(items) == 1
    assert items[0].external_id == "ADV-42"
    assert items[0].document_url == "https://jobs.example.gov.in/docs/42.pdf"
    assert next_url == "https://jobs.example.gov.in/jobs?page=2"
