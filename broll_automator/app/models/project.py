from __future__ import annotations

from pydantic import BaseModel


class ProjectRecord(BaseModel):
    title: str
    slug: str
    created_at: str
    project_dir: str
    input_path: str
    config_path: str
    mode: str
    style: str
    aggressiveness: str
    mock: bool
