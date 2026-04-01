from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from app.models.project import ProjectRecord
from app.models.query import SearchQuery
from app.models.result import SearchResult
from app.models.run_summary import RunSummary
from app.models.segment import Segment
from app.models.source_record import SourceRecord
from app.services.notes_service import build_notes
from app.utils.files import read_json, write_csv, write_json, write_text


def write_outputs(
    *,
    project: ProjectRecord,
    project_dir: Path,
    segments: list[Segment],
    queries: list[SearchQuery],
    results: list[SearchResult],
    source_records: list[SourceRecord],
    warnings: list[str],
    errors: list[str],
) -> RunSummary:
    shot_suggestions, edit_notes = build_notes(segments, results)

    output_files: list[str] = []
    output_files.append(str(write_json(project_dir / "segments.json", [item.model_dump() for item in segments])))
    output_files.append(str(write_json(project_dir / "queries.json", [item.model_dump() for item in queries])))
    output_files.append(str(write_json(project_dir / "raw_results.json", [item.model_dump() for item in results])))
    output_files.append(str(write_csv(project_dir / "article_links.csv", _link_rows(results, {"article", "webpage"}), _link_fields())))
    output_files.append(str(write_csv(project_dir / "video_links.csv", _link_rows(results, {"video"}), _link_fields())))
    output_files.append(str(write_csv(project_dir / "image_links.csv", _link_rows(results, {"image"}), _link_fields())))
    output_files.append(
        str(
            write_csv(
                project_dir / "asset_manifest.csv",
                [record.model_dump() for record in source_records],
                [
                    "result_id",
                    "segment_id",
                    "source_name",
                    "result_type",
                    "title",
                    "url",
                    "local_path",
                    "status",
                    "screenshot_path",
                    "score",
                ],
            )
        )
    )

    templates = _template_env(Path(__file__).resolve().parent.parent / "templates")
    link_context = {
        "project": project,
        "segments": segments,
        "grouped_results": _group_results(segments, results),
    }
    output_files.append(str(write_text(project_dir / "link_list.md", templates.get_template("link_list.md.j2").render(link_context))))
    output_files.append(
        str(
            write_text(
                project_dir / "shot_suggestions.md",
                templates.get_template("shot_suggestions.md.j2").render(project=project, suggestions=shot_suggestions),
            )
        )
    )
    output_files.append(
        str(
            write_text(
                project_dir / "edit_notes.md",
                templates.get_template("edit_notes.md.j2").render(project=project, notes=edit_notes),
            )
        )
    )

    run_summary_path = project_dir / "run_summary.json"
    output_files.append(str(run_summary_path))

    summary = RunSummary(
        project=project,
        segment_count=len(segments),
        query_count=len(queries),
        result_count=len(results),
        output_files=output_files,
        warnings=warnings,
        errors=errors,
    )
    write_json(run_summary_path, summary.model_dump())
    return summary


def export_existing_project(project_dir: Path) -> dict[str, object]:
    project = ProjectRecord.model_validate(read_json(project_dir / "project.json"))
    segments = [Segment.model_validate(item) for item in read_json(project_dir / "segments.json")]
    queries = [SearchQuery.model_validate(item) for item in read_json(project_dir / "queries.json")]
    results = [SearchResult.model_validate(item) for item in read_json(project_dir / "raw_results.json")]
    source_records = _rebuild_source_records(results)
    summary = write_outputs(
        project=project,
        project_dir=project_dir,
        segments=segments,
        queries=queries,
        results=results,
        source_records=source_records,
        warnings=["Exports regenerated from existing project data."],
        errors=[],
    )
    return summary.model_dump()


def _rebuild_source_records(results: list[SearchResult]) -> list[SourceRecord]:
    return [
        SourceRecord(
            result_id=result.result_id,
            segment_id=result.segment_id,
            source_name=result.source_name,
            result_type=result.result_type.value,
            title=result.title,
            url=result.url,
            score=result.score,
        )
        for result in results
    ]


def _link_rows(results: list[SearchResult], allowed_types: set[str]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for result in results:
        if result.result_type.value not in allowed_types:
            continue
        rows.append(
            {
                "segment_id": result.segment_id,
                "query_id": result.query_id,
                "source_name": result.source_name,
                "result_type": result.result_type.value,
                "title": result.title,
                "url": result.url,
                "score": result.score,
            }
        )
    return rows


def _link_fields() -> list[str]:
    return ["segment_id", "query_id", "source_name", "result_type", "title", "url", "score"]


def _group_results(segments: list[Segment], results: list[SearchResult]) -> list[dict[str, object]]:
    grouped: dict[str, list[SearchResult]] = defaultdict(list)
    for result in results:
        grouped[result.segment_id].append(result)
    return [{"segment": segment, "results": grouped.get(segment.segment_id, [])} for segment in segments]


def _template_env(templates_dir: Path) -> Environment:
    return Environment(loader=FileSystemLoader(str(templates_dir)), trim_blocks=True, lstrip_blocks=True)
