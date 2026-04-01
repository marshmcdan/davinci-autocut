from __future__ import annotations

import argparse
import sys

from paperedit.models import EditorialMode, PipelineConfig
from paperedit.pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="paperedit",
        description="Build transcript-to-paper-edit handoff files for spoken-word footage.",
    )
    parser.add_argument("--input", required=True, help="Path to a video, JSON transcript, subtitle file, or plain-text transcript.")
    parser.add_argument("--source-video", help="Optional source video path to include in output metadata when input is a transcript file.")
    parser.add_argument("--project-name", help="Optional project name for the output folder.")
    parser.add_argument("--output-dir", help="Optional output root directory. Defaults to ./paperedit-output")
    parser.add_argument(
        "--mode",
        default=EditorialMode.LOGICAL.value,
        choices=[mode.value for mode in EditorialMode],
        help="Editorial weighting preset.",
    )
    parser.add_argument("--target-duration", type=int, default=180, help="Target selected duration in seconds.")
    parser.add_argument("--frame-rate", type=float, default=24.0, help="Frame rate used for timecode formatting.")
    parser.add_argument("--transcript-only", action="store_true", help="Stop after transcript normalization exports.")
    parser.add_argument("--heuristic-only", action="store_true", help="Disable future LLM-assisted steps and use only heuristics.")
    parser.add_argument("--max-alternates", type=int, default=3, help="Maximum number of alternates to export.")
    parser.add_argument("--no-pickups", action="store_true", help="Disable pickup suggestions output.")
    parser.add_argument("--transcript-model", default="base", help="Whisper model name to use when transcribing video input.")
    parser.add_argument("--gap-threshold", type=float, default=1.5, help="Gap threshold used for thought-block splitting.")
    parser.add_argument("--max-block-seconds", type=float, default=35.0, help="Maximum block duration before forcing a split.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = PipelineConfig(
        input_path=args.input,
        source_video=args.source_video,
        output_dir=args.output_dir,
        project_name=args.project_name,
        mode=EditorialMode(args.mode),
        target_duration=args.target_duration,
        frame_rate=args.frame_rate,
        transcript_only=args.transcript_only,
        heuristic_only=args.heuristic_only,
        max_alternates=args.max_alternates,
        no_pickups=args.no_pickups,
        transcript_model=args.transcript_model,
        gap_threshold=args.gap_threshold,
        max_block_seconds=args.max_block_seconds,
    )
    try:
        result = run_pipeline(config)
    except Exception as exc:  # pragma: no cover - exercised through CLI behavior
        print(f"paperedit failed: {exc}", file=sys.stderr)
        return 1

    print(f"Output folder: {result.context.output_dir}")
    print(f"Raw segments: {len(result.raw_segments)}")
    print(f"Thought blocks: {len(result.thought_blocks)}")
    if result.selected_edit is not None:
        print(f"Selected blocks: {len(result.selected_edit.sequence)}")
        print(f"Selected duration: {result.selected_edit.estimated_selected_duration_seconds:.2f}s")
    if result.context.warnings:
        print("Warnings:")
        for warning in result.context.warnings:
            print(f"- {warning}")
    return 0
