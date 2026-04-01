from __future__ import annotations


def seconds_to_timecode(seconds: float, frame_rate: float) -> str:
    frame_rate = max(1.0, float(frame_rate))
    fps_int = max(1, int(round(frame_rate)))
    total_frames = max(0, int(round(float(seconds) * frame_rate)))
    frames = total_frames % fps_int
    whole_seconds = total_frames // fps_int
    hours = whole_seconds // 3600
    minutes = (whole_seconds % 3600) // 60
    secs = whole_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}:{frames:02d}"
