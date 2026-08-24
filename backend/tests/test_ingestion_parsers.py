from pathlib import Path

from app.ingestion.parsers import UpscRecruitmentParser


FIXTURES = Path(__file__).parent / "fixtures"


def test_upsc_parser_extracts_current_advertisement_shape() -> None:
    html = (FIXTURES / "upsc_recruitment.html").read_bytes()
    items = UpscRecruitmentParser().parse(
        html,
        page_url="https://www.upsc.gov.in/recruitment/recruitment-advertisement",
    )

    assert len(items) == 2
    assert items[0].external_id == "51/2026-special"
    assert items[0].title == "Advertisement No.51 - 2026 (Special)"
    assert items[0].document_url == (
        "https://www.upsc.gov.in/sites/default/files/AdvtNo-51-2026-Special-Engl-240726.pdf"
    )
    assert items[1].external_id == "09/2026"
    assert items[0].discovery_hash != items[1].discovery_hash
