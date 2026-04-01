from __future__ import annotations

from app.constants import SEGMENT_ID_PREFIX
from app.models.segment import Segment
from app.utils.text import group_sentences, split_paragraphs, split_sentences


def segment_text(text: str, *, max_paragraph_chars: int, max_segment_sentences: int) -> list[Segment]:
    segments: list[Segment] = []
    paragraphs = split_paragraphs(text)

    for paragraph in paragraphs:
        sentences = split_sentences(paragraph)
        needs_split = len(paragraph) > max_paragraph_chars or len(sentences) > max_segment_sentences
        chunks = group_sentences(sentences, max_segment_sentences) if needs_split else [paragraph.strip()]
        for chunk in chunks:
            if not chunk.strip():
                continue
            segment_id = f"{SEGMENT_ID_PREFIX}{len(segments) + 1:02d}"
            segments.append(
                Segment(
                    segment_id=segment_id,
                    order=len(segments) + 1,
                    text=chunk.strip(),
                )
            )
    return segments
