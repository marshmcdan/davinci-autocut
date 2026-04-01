from __future__ import annotations

import re
from collections import Counter

from app.constants import ABSTRACT_TOPICS, PLATFORMS, STOPWORDS, TONE_WORDS, VISUAL_MOTIFS
from app.models.segment import Segment
from app.utils.dedupe import unique_by


CAPITALIZED_RE = re.compile(r"\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*\b")
PLACE_RE = re.compile(r"\b(?:in|from|at|near|across)\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*)")
TOKEN_RE = re.compile(r"\b[a-zA-Z][a-zA-Z'-]*\b")


def annotate_segments(segments: list[Segment]) -> list[Segment]:
    return [annotate_segment(segment) for segment in segments]


def annotate_segment(segment: Segment) -> Segment:
    text = segment.text
    lowered = text.lower()
    tokens = [token.lower() for token in TOKEN_RE.findall(text)]
    filtered_tokens = [token for token in tokens if token not in STOPWORDS and len(token) > 2]
    token_counts = Counter(filtered_tokens)

    organizations = unique_by(CAPITALIZED_RE.findall(text), lambda item: item.lower())
    platforms = sorted([platform for platform in PLATFORMS if platform in lowered])
    places = unique_by(PLACE_RE.findall(text), lambda item: item.lower())
    repeated_terms = sorted([token for token, count in token_counts.items() if count > 1])
    visual_motifs = sorted([motif for motif in VISUAL_MOTIFS if motif in lowered])
    abstract_topics = sorted([topic for topic in ABSTRACT_TOPICS if topic in lowered])
    tone_words = sorted([word for word in TONE_WORDS if word in lowered])

    return segment.model_copy(
        update={
            "entities": {
                "organizations": organizations,
                "platforms": platforms,
                "places": places,
                "repeated_terms": repeated_terms,
            },
            "visual_motifs": visual_motifs,
            "abstract_topics": abstract_topics,
            "tone_words": tone_words,
        }
    )
