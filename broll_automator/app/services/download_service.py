from __future__ import annotations

from pathlib import Path

from app.models.result import SearchResult
from app.models.source_record import SourceRecord
from app.utils.files import write_text
from app.utils.slug import slugify


def prepare_downloads(project_dir: Path, results: list[SearchResult], mock: bool) -> list[SourceRecord]:
    downloads_dir = project_dir / "downloads"
    records: list[SourceRecord] = []
    for result in results:
        local_path: Path | None = None
        status = "manual_review_required"
        if mock and result.result_type.value in {"image", "video", "archive"}:
            filename = f"{result.segment_id}_{slugify(result.title)[:40] or 'asset'}.txt"
            local_path = downloads_dir / filename
            write_text(local_path, f"{result.title}\n{result.url}\n{result.snippet}\n")
            status = "mock_placeholder_created"
        records.append(
            SourceRecord(
                result_id=result.result_id,
                segment_id=result.segment_id,
                source_name=result.source_name,
                result_type=result.result_type.value,
                title=result.title,
                url=result.url,
                local_path=str(local_path) if local_path else None,
                status=status,
                score=result.score,
            )
        )
    return records
