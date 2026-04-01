from __future__ import annotations

import re


SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def normalize_text(text: str) -> str:
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned


def split_paragraphs(text: str) -> list[str]:
    normalized = normalize_text(text)
    return [chunk.strip() for chunk in re.split(r"\n\s*\n", normalized) if chunk.strip()]


def split_sentences(text: str) -> list[str]:
    parts = [part.strip() for part in SENTENCE_SPLIT_RE.split(text.strip()) if part.strip()]
    return parts or ([text.strip()] if text.strip() else [])


def group_sentences(sentences: list[str], max_sentences: int) -> list[str]:
    if max_sentences <= 0:
        return [" ".join(sentences).strip()] if sentences else []
    output: list[str] = []
    for start in range(0, len(sentences), max_sentences):
        chunk = " ".join(sentences[start : start + max_sentences]).strip()
        if chunk:
            output.append(chunk)
    return output
