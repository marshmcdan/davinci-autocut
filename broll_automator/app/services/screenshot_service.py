from __future__ import annotations

from pathlib import Path

from app.models.result import SearchResult
from app.models.source_record import SourceRecord
from app.utils.files import write_text
from app.utils.slug import slugify


def prepare_screenshots(project_dir: Path, results: list[SearchResult], mock: bool) -> dict[str, str]:
    screenshots_dir = project_dir / "screenshots"
    records: dict[str, str] = {}
    if not mock:
        return records

    for result in results:
        if result.result_type.value not in {"article", "webpage"}:
            continue
        filename = f"{result.segment_id}_{slugify(result.title)[:40] or 'page'}.txt"
        screenshot_path = screenshots_dir / filename
        write_text(
            screenshot_path,
            f"Mock screenshot placeholder\nTitle: {result.title}\nURL: {result.url}\n",
        )
        records[result.result_id] = str(screenshot_path)
    return records


def apply_screenshot_paths(source_records: list[SourceRecord], screenshot_records: dict[str, str]) -> list[SourceRecord]:
    output: list[SourceRecord] = []
    for record in source_records:
        output.append(record.model_copy(update={"screenshot_path": screenshot_records.get(record.result_id)}))
    return output
