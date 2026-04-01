from __future__ import annotations

from pathlib import Path

from paperedit.io_utils import to_data, write_csv, write_json, write_text
from paperedit.models import ProjectResult, SelectedEdit, SequenceItem, TranscriptSegment
from paperedit.text_utils import clip_text
from paperedit.timecode import seconds_to_timecode


def export_transcript_artifacts(result: ProjectResult) -> None:
    output_dir = Path(result.context.output_dir)
    write_json(output_dir / "raw_transcript.json", result.raw_segments)
    write_json(output_dir / "normalized_transcript.json", result.normalized_segments)
    write_text(output_dir / "transcript.txt", build_transcript_text(result.normalized_segments))


def export_editorial_artifacts(result: ProjectResult) -> None:
    output_dir = Path(result.context.output_dir)
    write_json(output_dir / "thought_blocks.json", result.thought_blocks)
    write_json(output_dir / "scored_blocks.json", result.scored_blocks)
    if result.selected_edit is not None:
        write_json(output_dir / "selected_edit.json", result.selected_edit)
        write_text(output_dir / "paper_edit.md", build_paper_edit_markdown(result))
        write_text(output_dir / "project_summary.md", build_project_summary_markdown(result))
        write_csv(
            output_dir / "cut_list.csv",
            fieldnames=[
                "order",
                "role",
                "block_id",
                "segment_ids",
                "start_seconds",
                "end_seconds",
                "start_tc",
                "end_tc",
                "duration_seconds",
                "text",
            ],
            rows=build_cut_list_rows(result.selected_edit, result.context.frame_rate),
        )
    write_json(output_dir / "alternates.json", result.alternates)
    write_text(output_dir / "pickup_suggestions.md", build_pickup_markdown(result.pickup_suggestions))


def build_transcript_text(segments: list[TranscriptSegment]) -> str:
    lines = []
    for segment in segments:
        lines.append(f"[{segment.start:0.2f}-{segment.end:0.2f}] {segment.text}")
    return "\n".join(lines) + ("\n" if lines else "")


def build_cut_list_rows(selected_edit: SelectedEdit, frame_rate: float) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for item in selected_edit.sequence:
        rows.append(
            {
                "order": str(item.order),
                "role": item.role,
                "block_id": item.block_id,
                "segment_ids": "|".join(item.segment_ids),
                "start_seconds": f"{item.start:.3f}",
                "end_seconds": f"{item.end:.3f}",
                "start_tc": seconds_to_timecode(item.start, frame_rate),
                "end_tc": seconds_to_timecode(item.end, frame_rate),
                "duration_seconds": f"{item.duration:.3f}",
                "text": item.text,
            }
        )
    return rows


def build_paper_edit_markdown(result: ProjectResult) -> str:
    selected_edit = result.selected_edit
    if selected_edit is None:
        return "# Paper Edit\n\nNo edit was selected.\n"

    lines = [
        f"# Paper Edit — {selected_edit.project_name}",
        "",
        "## Run Metadata",
        f"- Project: {selected_edit.project_name}",
        f"- Source Video: {selected_edit.source_video}",
        f"- Mode: {selected_edit.editorial_mode}",
        f"- Target Duration: {format_duration(selected_edit.target_duration_seconds)}",
        f"- Selected Duration: {selected_edit.estimated_selected_duration_seconds:.2f}s",
        "",
        "## Sequence",
        "",
    ]
    for item in selected_edit.sequence:
        lines.extend(
            [
                f"### {item.order}. {item.role.title()}",
                f"- Block: `{item.block_id}`",
                f"- Segments: `{', '.join(item.segment_ids)}`",
                f"- Timecode: `{seconds_to_timecode(item.start, result.context.frame_rate)}` -> `{seconds_to_timecode(item.end, result.context.frame_rate)}`",
                "",
                item.text,
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def build_project_summary_markdown(result: ProjectResult) -> str:
    lines = [
        f"# Project Summary — {result.context.project_name}",
        "",
        "## Metadata",
        f"- Source Video: {result.context.source_video}",
        f"- Mode: {result.context.editorial_mode.value}",
        f"- Target Duration: {format_duration(result.context.target_duration_seconds)}",
        f"- Frame Rate: {result.context.frame_rate:g}",
        f"- Raw Segments: {len(result.raw_segments)}",
        f"- Thought Blocks: {len(result.thought_blocks)}",
        f"- Selected Items: {len(result.selected_edit.sequence) if result.selected_edit else 0}",
        "",
        "## Warnings",
    ]
    warnings = list(result.context.warnings) + list(result.warnings)
    if warnings:
        lines.extend(f"- {warning}" for warning in warnings)
    else:
        lines.append("- None")
    lines.extend(
        [
            "",
            "## Deliverables",
            "- `raw_transcript.json`",
            "- `normalized_transcript.json`",
            "- `transcript.txt`",
            "- `thought_blocks.json`",
            "- `scored_blocks.json`",
            "- `selected_edit.json`",
            "- `paper_edit.md`",
            "- `cut_list.csv`",
            "- `alternates.json`",
            "- `pickup_suggestions.md`",
        ]
    )
    if result.selected_edit is not None:
        lines.extend(
            [
                "",
                "## Sequence Snapshot",
                *[
                    f"- {item.order}. {item.role}: {clip_text(item.text, 96)}"
                    for item in result.selected_edit.sequence
                ],
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def build_pickup_markdown(pickup_suggestions: list[str]) -> str:
    lines = ["# Pickup Suggestions", ""]
    if pickup_suggestions:
        lines.extend(f"- {suggestion}" for suggestion in pickup_suggestions)
    else:
        lines.append("- None")
    return "\n".join(lines).rstrip() + "\n"


def format_duration(value: int | None) -> str:
    if value is None:
        return "unspecified"
    return f"{value}s"
