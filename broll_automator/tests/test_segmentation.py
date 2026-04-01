from app.services.segment_service import segment_text


def test_segmentation_assigns_stable_ids() -> None:
    text = "First paragraph.\n\nSecond paragraph."
    segments = segment_text(text, max_paragraph_chars=300, max_segment_sentences=4)

    assert [segment.segment_id for segment in segments] == ["SEG01", "SEG02"]
    assert segments[0].text == "First paragraph."


def test_long_paragraph_splits_into_sentence_groups() -> None:
    text = "One. Two. Three. Four. Five."
    segments = segment_text(text, max_paragraph_chars=10, max_segment_sentences=2)

    assert len(segments) == 3
    assert segments[0].text == "One. Two."
