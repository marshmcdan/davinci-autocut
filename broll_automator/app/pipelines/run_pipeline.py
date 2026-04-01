from __future__ import annotations

from pathlib import Path

from app.config import AppConfig
from app.models.run_summary import RunSummary
from app.services.connector_registry import build_connector_registry
from app.services.download_service import prepare_downloads
from app.services.entity_service import annotate_segments
from app.services.export_service import write_outputs
from app.services.ingest_service import ingest_from_file, ingest_from_text
from app.services.logging_service import RunLogger
from app.services.project_service import create_project, load_project
from app.services.query_service import generate_queries
from app.services.ranking_service import rank_and_dedupe_results
from app.services.screenshot_service import apply_screenshot_paths, prepare_screenshots
from app.services.search_service import run_searches
from app.services.segment_service import segment_text


def run_broll_pipeline(
    *,
    title: str,
    text: str,
    input_path: Path | None,
    base_dir: Path,
    config: AppConfig,
    mode: str,
    style: str,
    aggressiveness: str,
    mock: bool,
) -> RunSummary:
    normalized_text = ingest_from_file(input_path) if input_path else ingest_from_text(text)
    project = create_project(
        title=title,
        source_text=normalized_text,
        projects_root=config.resolve_projects_dir(base_dir),
        mode=mode,
        style=style,
        aggressiveness=aggressiveness,
        mock=mock,
    )
    return _execute_pipeline(project=project, normalized_text=normalized_text, mock=mock, config=config)


def _execute_pipeline(*, project, normalized_text: str, mock: bool, config: AppConfig) -> RunSummary:
    project_dir = Path(project.project_dir)
    logger = RunLogger(project_dir)
    logger.info(f"Starting pipeline for '{project.title}'")

    segments = annotate_segments(
        segment_text(
            normalized_text,
            max_paragraph_chars=config.max_paragraph_chars,
            max_segment_sentences=config.max_segment_sentences,
        )
    )
    queries = generate_queries(segments)
    registry = build_connector_registry()
    raw_results, warnings = run_searches(
        queries=queries,
        segments=segments,
        registry=registry,
        mock=mock,
        logger=logger,
    )
    ranked_results = rank_and_dedupe_results(raw_results, queries, segments)
    source_records = prepare_downloads(project_dir, ranked_results, mock=mock)
    screenshot_records = prepare_screenshots(project_dir, ranked_results, mock=mock)
    source_records = apply_screenshot_paths(source_records, screenshot_records)

    summary = write_outputs(
        project=project,
        project_dir=project_dir,
        segments=segments,
        queries=queries,
        results=ranked_results,
        source_records=source_records,
        warnings=warnings,
        errors=[],
    )
    logger.info("Pipeline completed successfully.")
    return summary


def rerun_existing_project(
    project_dir: Path,
    *,
    base_dir: Path,
    config: AppConfig,
    mock_override: bool | None = None,
) -> RunSummary:
    project = load_project(project_dir)
    text = Path(project.input_path).read_text(encoding="utf-8")
    updated_project = project.model_copy(update={"mock": project.mock if mock_override is None else mock_override})
    return _execute_pipeline(project=updated_project, normalized_text=text, mock=updated_project.mock, config=config)
