from __future__ import annotations

from pathlib import Path

from app.utils.text import normalize_text


def ingest_from_file(path: Path) -> str:
    return normalize_text(path.read_text(encoding="utf-8"))


def ingest_from_text(text: str) -> str:
    return normalize_text(text)
