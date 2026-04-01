from __future__ import annotations

from paperedit.models import ThoughtBlock, TranscriptSegment
from paperedit.text_utils import clip_text, jaccard_similarity, top_keywords


TRANSITION_PREFIXES = (
    "anyway",
    "but",
    "here's the thing",
    "meanwhile",
    "now",
    "on the other hand",
    "so",
    "the point is",
    "that said",
)


def build_thought_blocks(
    segments: list[TranscriptSegment],
    gap_threshold: float = 1.5,
    max_block_seconds: float = 35.0,
    min_block_seconds: float = 8.0,
) -> list[ThoughtBlock]:
    if not segments:
        return []

    blocks: list[ThoughtBlock] = []
    current: list[TranscriptSegment] = [segments[0]]

    for segment in segments[1:]:
        previous = current[-1]
        if should_start_new_block(current, previous, segment, gap_threshold, max_block_seconds, min_block_seconds):
            blocks.append(make_block(current, len(blocks) + 1))
            current = [segment]
        else:
            current.append(segment)

    blocks.append(make_block(current, len(blocks) + 1))
    return blocks


def should_start_new_block(
    current: list[TranscriptSegment],
    previous: TranscriptSegment,
    upcoming: TranscriptSegment,
    gap_threshold: float,
    max_block_seconds: float,
    min_block_seconds: float,
) -> bool:
    gap = max(0.0, float(upcoming.start) - float(previous.end))
    block_duration = max(0.0, float(current[-1].end) - float(current[0].start))
    if gap > gap_threshold:
        return True
    if block_duration >= max_block_seconds:
        return True
    if block_duration < min_block_seconds:
        return False

    previous_text = previous.text.strip().lower()
    upcoming_text = upcoming.text.strip().lower()
    overlap = jaccard_similarity(" ".join(item.text for item in current[-2:]), upcoming.text)

    if starts_new_topic(upcoming_text) and overlap < 0.15:
        return True
    if previous_text.endswith((".", "?", "!")) and gap >= min(0.4, gap_threshold * 0.5) and overlap < 0.05:
        return True
    return False


def starts_new_topic(text: str) -> bool:
    return any(text.startswith(prefix) for prefix in TRANSITION_PREFIXES)


def make_block(segments: list[TranscriptSegment], index: int) -> ThoughtBlock:
    text = " ".join(segment.text for segment in segments).strip()
    keywords = top_keywords(text)
    label = " / ".join(word.title() for word in keywords) if keywords else clip_text(text, limit=36)
    return ThoughtBlock(
        block_id=f"block_{index:04d}",
        segment_ids=[segment.segment_id for segment in segments],
        start=float(segments[0].start),
        end=float(segments[-1].end),
        text=text,
        label=label or None,
        topic=keywords[0] if keywords else None,
    )
