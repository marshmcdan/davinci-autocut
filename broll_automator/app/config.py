from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field

from app.constants import PROJECTS_DIRNAME


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class AppConfig(BaseModel):
    projects_dir: Path = Field(default=Path(PROJECTS_DIRNAME))
    default_mode: str = "youtube"
    default_style: str = "balanced"
    default_aggressiveness: str = "medium"
    mock_default: bool = True
    max_segment_sentences: int = 4
    max_paragraph_chars: int = 420
    source_connectors: list[str] = Field(
        default_factory=lambda: [
            "web_search",
            "news_search",
            "unsplash",
            "pexels",
            "wikimedia",
            "internet_archive",
        ]
    )
    unsplash_access_key: str | None = None
    pexels_api_key: str | None = None
    news_api_key: str | None = None

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            projects_dir=Path(os.getenv("BROLL_PROJECTS_DIR", PROJECTS_DIRNAME)),
            default_mode=os.getenv("BROLL_DEFAULT_MODE", "youtube"),
            default_style=os.getenv("BROLL_DEFAULT_STYLE", "balanced"),
            default_aggressiveness=os.getenv("BROLL_DEFAULT_AGGRESSIVENESS", "medium"),
            mock_default=_env_bool("BROLL_MOCK_DEFAULT", True),
            unsplash_access_key=os.getenv("BROLL_UNSPLASH_ACCESS_KEY"),
            pexels_api_key=os.getenv("BROLL_PEXELS_API_KEY"),
            news_api_key=os.getenv("BROLL_NEWS_API_KEY"),
        )

    def resolve_projects_dir(self, base_dir: Path) -> Path:
        projects_dir = self.projects_dir
        if not projects_dir.is_absolute():
            projects_dir = base_dir / projects_dir
        return projects_dir
