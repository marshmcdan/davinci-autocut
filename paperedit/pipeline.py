from __future__ import annotations

from paperedit.exporters import export_editorial_artifacts, export_transcript_artifacts
from paperedit.io_utils import create_project_context
from paperedit.models import PipelineConfig, ProjectResult
from paperedit.normalize import normalize_segments
from paperedit.score import score_thought_blocks
from paperedit.segment import build_thought_blocks
from paperedit.select import build_selected_edit
from paperedit.transcribe import load_source_segments


def run_pipeline(config: PipelineConfig) -> ProjectResult:
    normalized_config = config.normalized()
    context = create_project_context(normalized_config)
    raw_segments, ingest_warnings = load_source_segments(
        normalized_config.input_path,
        context.working_dir,
        normalized_config.transcript_model,
    )
    if not raw_segments:
        raise ValueError("No transcript segments were produced from the input.")

    normalized_segments = normalize_segments(raw_segments)
    if not normalized_segments:
        raise ValueError("All transcript segments were empty after normalization.")

    context.warnings.extend(ingest_warnings)
    result = ProjectResult(
        context=context,
        raw_segments=raw_segments,
        normalized_segments=normalized_segments,
        warnings=list(ingest_warnings),
    )
    export_transcript_artifacts(result)

    if normalized_config.transcript_only:
        return result

    result.thought_blocks = build_thought_blocks(
        normalized_segments,
        gap_threshold=normalized_config.gap_threshold,
        max_block_seconds=normalized_config.max_block_seconds,
    )
    result.scored_blocks = score_thought_blocks(result.thought_blocks, normalized_config.mode)
    result.selected_edit, result.alternates, result.pickup_suggestions = build_selected_edit(
        result.scored_blocks,
        project_name=context.project_name,
        source_video=context.source_video,
        mode=normalized_config.mode,
        target_duration=normalized_config.target_duration,
        max_alternates=normalized_config.max_alternates,
    )
    if normalized_config.no_pickups:
        result.pickup_suggestions = []

    export_editorial_artifacts(result)
    return result
