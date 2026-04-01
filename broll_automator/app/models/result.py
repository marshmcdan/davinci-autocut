from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.models.query import QueryType


class ResultType(str, Enum):
    ARTICLE = "article"
    VIDEO = "video"
    IMAGE = "image"
    WEBPAGE = "webpage"
    ARCHIVE = "archive"


class SearchResult(BaseModel):
    result_id: str
    segment_id: str
    query_id: str
    query_type: QueryType
    source_name: str
    result_type: ResultType
    title: str
    url: str
    snippet: str = ""
    creator: str | None = None
    license: str | None = None
    published_at: str | None = None
    score: float = 0.0
    tags: list[str] = Field(default_factory=list)
    raw_payload: dict[str, Any] = Field(default_factory=dict)
