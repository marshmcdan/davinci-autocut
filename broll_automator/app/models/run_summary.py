from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.project import ProjectRecord


class RunSummary(BaseModel):
    project: ProjectRecord
    segment_count: int
    query_count: int
    result_count: int
    output_files: list[str]
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
