from __future__ import annotations

from pydantic import BaseModel, Field


class Segment(BaseModel):
    segment_id: str
    order: int
    text: str
    entities: dict[str, list[str]] = Field(default_factory=dict)
    visual_motifs: list[str] = Field(default_factory=list)
    abstract_topics: list[str] = Field(default_factory=list)
    tone_words: list[str] = Field(default_factory=list)
