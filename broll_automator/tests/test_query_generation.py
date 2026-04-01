from app.services.entity_service import annotate_segments
from app.services.query_service import generate_queries
from app.services.segment_service import segment_text


def test_query_generation_creates_all_query_types() -> None:
    text = "Platforms reward outrage. People are starving for silence and ritual."
    segments = annotate_segments(segment_text(text, max_paragraph_chars=300, max_segment_sentences=4))
    queries = generate_queries(segments)

    assert len(queries) == 5
    assert {query.query_type.value for query in queries} == {
        "factual",
        "visual_literal",
        "visual_symbolic",
        "context",
        "platform_specific",
    }
