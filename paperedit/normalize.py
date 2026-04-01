from __future__ import annotations

import re

from paperedit.models import TranscriptSegment


WHITESPACE_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    return WHITESPACE_RE.sub(" ", text).strip()


def normalize_segments(segments: list[TranscriptSegment]) -> list[TranscriptSegment]:
    normalized: list[TranscriptSegment] = []
    for index, segment in enumerate(segments, start=1):
        text = normalize_text(segment.text)
        if not text:
            continue
        start = max(0.0, float(segment.start))
        end = max(start, float(segment.end))
        segment_id = segment.segment_id or f"seg_{index:04d}"
        normalized.append(
            TranscriptSegment(
                segment_id=segment_id,
                start=start,
                end=end,
                text=text,
                confidence=segment.confidence,
            )
        )
    return normalized
