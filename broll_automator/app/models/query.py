from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class QueryType(str, Enum):
    FACTUAL = "factual"
    VISUAL_LITERAL = "visual_literal"
    VISUAL_SYMBOLIC = "visual_symbolic"
    CONTEXT = "context"
    PLATFORM_SPECIFIC = "platform_specific"


class SearchQuery(BaseModel):
    query_id: str
    segment_id: str
    query_type: QueryType
    text: str
    source_targets: list[str] = Field(default_factory=list)
    notes: str | None = None
