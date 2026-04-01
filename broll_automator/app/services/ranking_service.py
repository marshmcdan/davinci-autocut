from __future__ import annotations

from app.constants import SOURCE_WEIGHTS
from app.models.query import SearchQuery
from app.models.result import SearchResult
from app.models.segment import Segment
from app.utils.dedupe import normalize_key


def rank_and_dedupe_results(
    results: list[SearchResult],
    queries: list[SearchQuery],
    segments: list[Segment],
) -> list[SearchResult]:
    by_query = {query.query_id: query for query in queries}
    by_segment = {segment.segment_id: segment for segment in segments}
    ranked = [
        _score_result(result, by_query[result.query_id], by_segment[result.segment_id])
        for result in results
    ]
    ranked.sort(key=lambda item: (item.segment_id, -item.score, item.title.lower()))

    deduped: list[SearchResult] = []
    seen: set[str] = set()
    for result in ranked:
        key = normalize_key(result.url or result.title)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(result)
    return deduped


def _score_result(result: SearchResult, query: SearchQuery, segment: Segment) -> SearchResult:
    query_terms = _tokenize(query.text)
    segment_terms = _tokenize(segment.text)
    result_terms = _tokenize(f"{result.title} {result.snippet}")
    query_overlap = len(query_terms & result_terms)
    segment_overlap = len(segment_terms & result_terms)
    source_bonus = SOURCE_WEIGHTS.get(result.source_name, 1.0)
    score = (query_overlap * 2.0) + (segment_overlap * 1.5) + source_bonus
    if result.result_type.value in {"image", "video"}:
        score += 0.5
    return result.model_copy(update={"score": round(score, 2)})


def _tokenize(text: str) -> set[str]:
    return {part.lower() for part in text.split() if part and len(part) > 2}
