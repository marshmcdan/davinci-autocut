from app.services.connector_registry import build_connector_registry
from app.services.entity_service import annotate_segments
from app.services.query_service import generate_queries
from app.services.segment_service import segment_text


def test_mock_connector_returns_normalized_results() -> None:
    registry = build_connector_registry()
    segments = annotate_segments(segment_text("Night phone scrolling in a dark room.", max_paragraph_chars=300, max_segment_sentences=4))
    query = generate_queries(segments)[1]

    results = registry["unsplash"].search(query, segments[0], mock=True)

    assert results
    assert all(result.segment_id == "SEG01" for result in results)
    assert all(result.source_name == "unsplash" for result in results)
    assert all(result.url.startswith("https://example.com/unsplash/") for result in results)
