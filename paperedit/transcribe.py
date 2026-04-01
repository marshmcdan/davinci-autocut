from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from paperedit.models import TranscriptSegment


VIDEO_SUFFIXES = {".avi", ".m4v", ".mkv", ".mov", ".mp4"}
TEXT_SUFFIXES = {".json", ".md", ".srt", ".txt", ".vtt"}


def load_source_segments(
    input_path: str,
    working_dir: str,
    transcript_model: str = "base",
) -> tuple[list[TranscriptSegment], list[str]]:
    path = Path(input_path).expanduser()
    if not path.exists():
        raise FileNotFoundError(f"Input file does not exist: {path}")

    suffix = path.suffix.lower()
    if suffix in VIDEO_SUFFIXES:
        return transcribe_video_file(path, Path(working_dir), transcript_model), []
    if suffix == ".json":
        return load_json_segments(path), []
    if suffix in {".srt", ".vtt"}:
        return parse_subtitle_file(path), []
    if suffix in {".txt", ".md"}:
        segments = parse_plain_text_file(path)
        return segments, ["Using synthetic timings generated from plain-text input."]
    raise ValueError(f"Unsupported input type: {path.suffix}")


def transcribe_video_file(video_path: Path, working_dir: Path, transcript_model: str) -> list[TranscriptSegment]:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("FFmpeg is required for video input, but it is not installed.")
    audio_path = working_dir / f"{video_path.stem}.wav"
    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        str(audio_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "FFmpeg audio extraction failed.")

    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:  # pragma: no cover - exercised only when dependency exists
        raise RuntimeError(
            "The faster_whisper package is required for video transcription, but it is not installed."
        ) from exc

    model = WhisperModel(transcript_model, device="auto")
    segments, _ = model.transcribe(str(audio_path), vad_filter=True)
    collected: list[TranscriptSegment] = []
    for index, segment in enumerate(segments, start=1):
        collected.append(
            TranscriptSegment(
                segment_id=f"seg_{index:04d}",
                start=float(segment.start),
                end=float(segment.end),
                text=str(segment.text).strip(),
                confidence=getattr(segment, "avg_logprob", None),
            )
        )
    return collected


def load_json_segments(path: Path) -> list[TranscriptSegment]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        if "segments" in payload:
            payload = payload["segments"]
        elif "results" in payload and isinstance(payload["results"], list):
            payload = payload["results"]
        else:
            raise ValueError("JSON transcript must be a list or contain a 'segments' list.")
    if not isinstance(payload, list):
        raise ValueError("JSON transcript must contain a list of segments.")

    segments: list[TranscriptSegment] = []
    cursor = 0.0
    for index, item in enumerate(payload, start=1):
        if not isinstance(item, dict):
            raise ValueError("Transcript segment entries must be objects.")
        text = str(item.get("text", "")).strip()
        if not text:
            continue
        start = item.get("start")
        end = item.get("end")
        if start is None or end is None:
            duration = max(1.0, len(text.split()) / 2.75)
            start = cursor
            end = start + duration
        start = float(start)
        end = max(start, float(end))
        cursor = end
        segments.append(
            TranscriptSegment(
                segment_id=str(item.get("segment_id") or item.get("id") or f"seg_{index:04d}"),
                start=start,
                end=end,
                text=text,
                confidence=float(item["confidence"]) if item.get("confidence") is not None else None,
            )
        )
    return segments


def parse_subtitle_file(path: Path) -> list[TranscriptSegment]:
    content = path.read_text(encoding="utf-8")
    lines = [line.rstrip("\n") for line in content.splitlines()]
    segments: list[TranscriptSegment] = []
    block: list[str] = []
    for line in lines:
        if line.strip():
            block.append(line)
            continue
        if block:
            maybe_segment = parse_subtitle_block(block, len(segments) + 1)
            if maybe_segment is not None:
                segments.append(maybe_segment)
            block = []
    if block:
        maybe_segment = parse_subtitle_block(block, len(segments) + 1)
        if maybe_segment is not None:
            segments.append(maybe_segment)
    return segments


def parse_subtitle_block(lines: list[str], index: int) -> TranscriptSegment | None:
    cleaned = [line.strip() for line in lines if line.strip()]
    if not cleaned:
        return None
    if cleaned[0].upper() == "WEBVTT":
        return None
    if "-->" not in cleaned[0] and len(cleaned) > 1 and "-->" in cleaned[1]:
        cleaned = cleaned[1:]
    if not cleaned or "-->" not in cleaned[0]:
        return None
    start_text, end_text = [part.strip() for part in cleaned[0].split("-->", 1)]
    text = " ".join(cleaned[1:]).strip()
    if not text:
        return None
    return TranscriptSegment(
        segment_id=f"seg_{index:04d}",
        start=parse_timestamp(start_text),
        end=parse_timestamp(end_text),
        text=text,
        confidence=None,
    )


def parse_timestamp(value: str) -> float:
    cleaned = value.replace(",", ".")
    parts = cleaned.split(":")
    if len(parts) == 3:
        hours, minutes, seconds = parts
    elif len(parts) == 2:
        hours = "0"
        minutes, seconds = parts
    else:
        raise ValueError(f"Unsupported timestamp value: {value}")
    return (int(hours) * 3600) + (int(minutes) * 60) + float(seconds)


def parse_plain_text_file(path: Path) -> list[TranscriptSegment]:
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    segments: list[TranscriptSegment] = []
    cursor = 0.0
    for index, line in enumerate(lines, start=1):
        duration = max(1.2, len(line.split()) / 2.75)
        segments.append(
            TranscriptSegment(
                segment_id=f"seg_{index:04d}",
                start=cursor,
                end=cursor + duration,
                text=line,
                confidence=None,
            )
        )
        cursor += duration + 0.15
    return segments
