from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class SourceMode(str, Enum):
    TIMELINE = "timeline"
    MEDIA_POOL = "media_pool"


class ActionMode(str, Enum):
    NARRATIVE = "narrative"
    SHUFFLE_ASSEMBLY = "shuffle_assembly"
    FIXED_LENGTH = "fixed_length"


class OrderMode(str, Enum):
    CHRONOLOGICAL = "chronological"
    SHUFFLE = "shuffle"


class AudioMode(str, Enum):
    LINKED = "linked"
    VIDEO_ONLY = "video_only"


@dataclass(slots=True)
class Settings:
    source_mode: SourceMode = SourceMode.TIMELINE
    source_track_index: int = 1
    source_folder_path: str = ""
    action_mode: ActionMode = ActionMode.NARRATIVE
    order_mode: OrderMode = OrderMode.CHRONOLOGICAL
    audio_mode: AudioMode = AudioMode.LINKED
    seed: int = 2
    target_seconds: float = 23.0
    intro_seconds: float = 2.5
    intro_slices: int = 12
    ramp_start_seconds: float = 1.2
    ramp_end_seconds: float = 0.25
    final_seconds: float = 2.0
    max_slices_per_clip: int = 1
    min_skip_seconds: float = 2.0
    max_skip_seconds: float = 6.15
    min_jump_seconds: float = 1.0
    max_jump_seconds: float = 20.0
    fixed_slice_seconds: float = 1.0
    section_seconds: float = 12.0
    output_video_track_name: str = "AutoCut V1"
    output_audio_track_name: str = "AutoCut V1 Audio"

    def normalized(self) -> "Settings":
        data = self.to_dict()
        data["source_track_index"] = max(1, int(self.source_track_index))
        data["seed"] = int(self.seed)
        data["target_seconds"] = max(0.1, float(self.target_seconds))
        data["intro_seconds"] = max(0.0, float(self.intro_seconds))
        data["intro_slices"] = max(1, int(self.intro_slices))
        data["ramp_start_seconds"] = max(0.04, float(self.ramp_start_seconds))
        data["ramp_end_seconds"] = max(0.04, float(self.ramp_end_seconds))
        data["final_seconds"] = max(0.0, float(self.final_seconds))
        data["max_slices_per_clip"] = max(1, int(self.max_slices_per_clip))
        data["min_skip_seconds"] = max(0.0, float(self.min_skip_seconds))
        data["max_skip_seconds"] = max(data["min_skip_seconds"], float(self.max_skip_seconds))
        data["min_jump_seconds"] = max(0.0, float(self.min_jump_seconds))
        data["max_jump_seconds"] = max(data["min_jump_seconds"], float(self.max_jump_seconds))
        data["fixed_slice_seconds"] = max(0.04, float(self.fixed_slice_seconds))
        data["section_seconds"] = max(0.1, float(self.section_seconds))
        data["source_mode"] = SourceMode(data["source_mode"])
        data["action_mode"] = ActionMode(data["action_mode"])
        data["order_mode"] = OrderMode(data["order_mode"])
        data["audio_mode"] = AudioMode(data["audio_mode"])
        return Settings(**data)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["source_mode"] = self.source_mode.value
        data["action_mode"] = self.action_mode.value
        data["order_mode"] = self.order_mode.value
        data["audio_mode"] = self.audio_mode.value
        return data

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "Settings":
        data = dict(payload)
        data["source_mode"] = SourceMode(data.get("source_mode", SourceMode.TIMELINE.value))
        data["action_mode"] = ActionMode(data.get("action_mode", ActionMode.NARRATIVE.value))
        data["order_mode"] = OrderMode(data.get("order_mode", OrderMode.CHRONOLOGICAL.value))
        data["audio_mode"] = AudioMode(data.get("audio_mode", AudioMode.LINKED.value))
        return cls(**data).normalized()


@dataclass(slots=True)
class SourceClip:
    source_id: str
    name: str
    media_pool_item: Any
    source_start_frame: int
    source_end_frame: int
    sort_key: tuple[Any, ...]
    origin: str

    @property
    def available_frames(self) -> int:
        return max(0, int(self.source_end_frame) - int(self.source_start_frame))


@dataclass(slots=True)
class PlannedSlice:
    source_id: str
    clip_name: str
    media_pool_item: Any
    start_frame: int
    end_frame: int
    record_frame: int
    note: str = ""

    @property
    def duration_frames(self) -> int:
        return max(0, int(self.end_frame) - int(self.start_frame))


@dataclass(slots=True)
class EditPlan:
    action_mode: ActionMode
    fps: float
    settings_snapshot: dict[str, Any]
    slices: list[PlannedSlice] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    source_count: int = 0

    @property
    def can_apply(self) -> bool:
        return not self.errors and bool(self.slices)

    @property
    def used_frames(self) -> int:
        return sum(item.duration_frames for item in self.slices)

    @property
    def used_seconds(self) -> float:
        if self.fps <= 0:
            return 0.0
        return self.used_frames / self.fps

    @property
    def target_seconds(self) -> float:
        return float(self.settings_snapshot.get("target_seconds") or self.settings_snapshot.get("section_seconds") or 0.0)


@dataclass(slots=True)
class SnapshotClip:
    media_pool_item: Any
    start_frame: int
    end_frame: int
    record_frame: int
    track_type: str
    track_index: int
    clip_name: str = ""


@dataclass(slots=True)
class TrackSnapshot:
    track_type: str
    track_name: str
    existed: bool
    track_index: int | None
    audio_subtype: str | None = None
    clips: list[SnapshotClip] = field(default_factory=list)


@dataclass(slots=True)
class OutputSnapshot:
    timeline_name: str
    video: TrackSnapshot
    audio: TrackSnapshot | None = None
