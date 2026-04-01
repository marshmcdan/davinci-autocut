from pathlib import Path

from app.services.ingest_service import ingest_from_file, ingest_from_text


def test_ingest_from_text_normalizes_spacing() -> None:
    text = "Line one.\r\n\r\nLine   two."
    assert ingest_from_text(text) == "Line one.\n\nLine two."


def test_ingest_from_file_reads_utf8(tmp_path: Path) -> None:
    sample = tmp_path / "sample.txt"
    sample.write_text("Alpha\n\nBeta", encoding="utf-8")
    assert ingest_from_file(sample) == "Alpha\n\nBeta"
