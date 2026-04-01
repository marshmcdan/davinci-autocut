from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from paperedit.models import PipelineConfig, ProjectContext


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = value.strip("-")
    return value or "paper-edit"


def ensure_unique_project_dir(root: Path, slug: str) -> Path:
    candidate = root / slug
    if not candidate.exists():
        return candidate
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return root / f"{slug}-{stamp}"


def create_project_context(config: PipelineConfig) -> ProjectContext:
    normalized = config.normalized()
    input_path = Path(normalized.input_path).expanduser()
    output_root = Path(normalized.output_dir or "paperedit-output").expanduser()
    project_name = normalized.project_name or input_path.stem or "paper-edit"
    project_slug = slugify(project_name)
    project_dir = ensure_unique_project_dir(output_root, project_slug)
    working_dir = project_dir / "working"
    working_dir.mkdir(parents=True, exist_ok=True)
    source_video = str(Path(normalized.source_video).expanduser()) if normalized.source_video else str(input_path)
    return ProjectContext(
        project_name=project_name,
        input_path=str(input_path),
        source_video=source_video,
        output_dir=str(project_dir),
        working_dir=str(working_dir),
        frame_rate=normalized.frame_rate,
        editorial_mode=normalized.mode,
        target_duration_seconds=normalized.target_duration,
    )


def to_data(value: Any) -> Any:
    if is_dataclass(value):
        return {key: to_data(item) for key, item in asdict(value).items()}
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): to_data(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [to_data(item) for item in value]
    return value


def write_json(path: str | Path, payload: Any) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(json.dumps(to_data(payload), indent=2), encoding="utf-8")


def write_text(path: str | Path, text: str) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(text, encoding="utf-8")


def write_csv(path: str | Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
