import json
from pathlib import Path

from app.ingestion.storage import LocalArtifactStore


def test_content_addressed_archive_is_idempotent(tmp_path: Path) -> None:
    store = LocalArtifactStore(tmp_path)
    first = store.archive(
        source_key="upsc",
        url="https://www.upsc.gov.in/test.pdf",
        content=b"%PDF-1.4 test",
        content_type="application/pdf",
        headers={"ETag": '"abc"'},
    )
    second = store.archive(
        source_key="upsc",
        url="https://www.upsc.gov.in/test.pdf",
        content=b"%PDF-1.4 test",
        content_type="application/pdf",
        headers={"ETag": '"abc"'},
    )

    assert first.sha256 == second.sha256
    assert first.relative_path == second.relative_path
    artifact = tmp_path / first.relative_path
    sidecar = tmp_path / first.sidecar_relative_path
    assert artifact.read_bytes() == b"%PDF-1.4 test"
    metadata = json.loads(sidecar.read_text())
    assert metadata["url"] == "https://www.upsc.gov.in/test.pdf"
    assert metadata["sha256"] == first.sha256
