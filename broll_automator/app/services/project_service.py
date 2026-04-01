from __future__ import annotations

from pathlib import Path

from app.models.project import ProjectRecord
from app.utils.files import ensure_dir, write_json, write_text
from app.utils.slug import slugify
from app.utils.time import timestamp_slug, utc_now_iso


def create_project(
    *,
    title: str,
    source_text: str,
    projects_root: Path,
    mode: str,
    style: str,
    aggressiveness: str,
    mock: bool,
) -> ProjectRecord:
    ensure_dir(projects_root)
    slug = slugify(title)
    created_at = utc_now_iso()
    project_dir = projects_root / f"{timestamp_slug()}_{slug}"
    ensure_dir(project_dir)
    ensure_dir(project_dir / "logs")
    ensure_dir(project_dir / "downloads")
    ensure_dir(project_dir / "screenshots")

    input_path = project_dir / "input_script.txt"
    config_path = project_dir / "config.json"
    write_text(input_path, source_text)

    project = ProjectRecord(
        title=title,
        slug=slug,
        created_at=created_at,
        project_dir=str(project_dir),
        input_path=str(input_path),
        config_path=str(config_path),
        mode=mode,
        style=style,
        aggressiveness=aggressiveness,
        mock=mock,
    )
    write_json(config_path, project.model_dump())
    write_json(project_dir / "project.json", project.model_dump())
    return project


def load_project(project_dir: Path) -> ProjectRecord:
    payload = (project_dir / "project.json").read_text(encoding="utf-8")
    return ProjectRecord.model_validate_json(payload)
