from __future__ import annotations

from collections import defaultdict

from app.models.result import SearchResult
from app.models.segment import Segment


def build_notes(
    segments: list[Segment],
    results: list[SearchResult],
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    by_segment: dict[str, list[SearchResult]] = defaultdict(list)
    for result in results:
        by_segment[result.segment_id].append(result)

    shot_suggestions: list[dict[str, object]] = []
    edit_notes: list[dict[str, object]] = []

    for segment in segments:
        top_results = by_segment.get(segment.segment_id, [])[:3]
        literal = segment.visual_motifs[:3] or ["human detail", "environment texture"]
        symbolic = segment.tone_words[:2] or segment.abstract_topics[:2] or ["contrast", "rhythm"]
        source_ideas = [result.title for result in top_results]

        shot_suggestions.append(
            {
                "segment_id": segment.segment_id,
                "segment_text": segment.text,
                "literal": literal,
                "symbolic": symbolic,
                "source_ideas": source_ideas,
            }
        )
        edit_notes.append(
            {
                "segment_id": segment.segment_id,
                "segment_text": segment.text,
                "note": _compose_edit_note(segment, top_results),
            }
        )

    return shot_suggestions, edit_notes


def _compose_edit_note(segment: Segment, top_results: list[SearchResult]) -> str:
    if not top_results:
        return "Use a simple texture bridge and hold on the spoken line until stronger source material is found."
    result_types = ", ".join(sorted({result.result_type.value for result in top_results}))
    return (
        f"Open with literal b-roll tied to {segment.segment_id}, then layer {result_types} references "
        "for context before returning to a calmer detail shot."
    )
