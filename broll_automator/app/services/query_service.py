from __future__ import annotations

from app.models.query import QueryType, SearchQuery
from app.models.segment import Segment


def generate_queries(segments: list[Segment]) -> list[SearchQuery]:
    queries: list[SearchQuery] = []
    for segment in segments:
        for query_type, source_targets, text in _query_specs(segment):
            queries.append(
                SearchQuery(
                    query_id=f"{segment.segment_id}_{query_type.value}",
                    segment_id=segment.segment_id,
                    query_type=query_type,
                    text=text,
                    source_targets=source_targets,
                )
            )
    return queries


def _query_specs(segment: Segment) -> list[tuple[QueryType, list[str], str]]:
    topic = _primary_topic(segment)
    motifs = " ".join(segment.visual_motifs[:3]) or "cinematic scene"
    tone = " ".join(segment.tone_words[:2]) or "mood"

    return [
        (
            QueryType.FACTUAL,
            ["web_search", "news_search", "wikimedia"],
            f"{topic} explainer background context",
        ),
        (
            QueryType.VISUAL_LITERAL,
            ["unsplash", "pexels", "wikimedia"],
            f"{motifs} {topic} stock footage",
        ),
        (
            QueryType.VISUAL_SYMBOLIC,
            ["unsplash", "pexels"],
            f"{tone} {topic} symbolic b roll",
        ),
        (
            QueryType.CONTEXT,
            ["web_search", "news_search", "internet_archive"],
            f"{topic} history timeline references",
        ),
        (
            QueryType.PLATFORM_SPECIFIC,
            ["unsplash", "pexels", "wikimedia", "internet_archive"],
            f"{topic} editorial visual reference",
        ),
    ]


def _primary_topic(segment: Segment) -> str:
    parts: list[str] = []
    for category in ("platforms", "organizations", "places", "repeated_terms"):
        parts.extend(segment.entities.get(category, []))
    parts.extend(segment.abstract_topics)
    if parts:
        cleaned = [part.replace("_", " ") for part in parts if part]
        return " ".join(cleaned[:4])
    words = segment.text.split()
    return " ".join(words[:8]).strip() or segment.segment_id
