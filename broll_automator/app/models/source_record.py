from __future__ import annotations

from pydantic import BaseModel


class SourceRecord(BaseModel):
    result_id: str
    segment_id: str
    source_name: str
    result_type: str
    title: str
    url: str
    local_path: str | None = None
    status: str = "manual_review_required"
    screenshot_path: str | None = None
    score: float = 0.0
