from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class EditorialMode(str, Enum):
    RAW = "raw"
    CONCISE = "concise"
    LOGICAL = "logical"
    PUNCHY = "punchy"
    PHILOSOPHICAL = "philosophical"


@dataclass(slots=True)
class PipelineConfig:
    input_path: str
    source_video: str | None = None
    output_dir: str | None = None
    project_name: str | None = None
    mode: EditorialMode = EditorialMode.LOGICAL
    target_duration: int | None = 180
    frame_rate: float = 24.0
    transcript_only: bool = False
    heuristic_only: bool = False
    max_alternates: int = 3
    no_pickups: bool = False
    transcript_model: str = "base"
    gap_threshold: float = 1.5
    max_block_seconds: float = 35.0

    def normalized(self) -> "PipelineConfig":
        target_duration = self.target_duration
        if target_duration is not None:
            target_duration = max(1, int(target_duration))
        return PipelineConfig(
            input_path=str(self.input_path).strip(),
            source_video=str(self.source_video).strip() if self.source_video else None,
            output_dir=str(self.output_dir).strip() if self.output_dir else None,
            project_name=str(self.project_name).strip() if self.project_name else None,
            mode=EditorialMode(self.mode),
            target_duration=target_duration,
            frame_rate=max(1.0, float(self.frame_rate)),
            transcript_only=bool(self.transcript_only),
            heuristic_only=bool(self.heuristic_only),
            max_alternates=max(0, int(self.max_alternates)),
            no_pickups=bool(self.no_pickups),
            transcript_model=str(self.transcript_model).strip() or "base",
            gap_threshold=max(0.1, float(self.gap_threshold)),
            max_block_seconds=max(3.0, float(self.max_block_seconds)),
        )


@dataclass(slots=True)
class ProjectContext:
    project_name: str
    input_path: str
    source_video: str
    output_dir: str
    working_dir: str
    frame_rate: float
    editorial_mode: EditorialMode
    target_duration_seconds: int | None = None
    warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class TranscriptSegment:
    segment_id: str
    start: float
    end: float
    text: str
    confidence: float | None = None

    @property
    def duration(self) -> float:
        return max(0.0, float(self.end) - float(self.start))


@dataclass(slots=True)
class ThoughtBlock:
    block_id: str
    segment_ids: list[str]
    start: float
    end: float
    text: str
    label: str | None = None
    topic: str | None = None

    @property
    def duration(self) -> float:
        return max(0.0, float(self.end) - float(self.start))


@dataclass(slots=True)
class BlockScores:
    clarity: float
    relevance: float
    originality: float
    emotional_force: float
    hook_potential: float
    closing_potential: float
    redundancy_penalty: float
    composite_score: float


@dataclass(slots=True)
class ScoredBlock:
    block: ThoughtBlock
    scores: BlockScores
    rationale: str | None = None


@dataclass(slots=True)
class SequenceItem:
    order: int
    role: str
    block_id: str
    segment_ids: list[str]
    start: float
    end: float
    text: str
    confidence: float | None = None

    @property
    def duration(self) -> float:
        return max(0.0, float(self.end) - float(self.start))


@dataclass(slots=True)
class SelectedEdit:
    project_name: str
    source_video: str
    editorial_mode: str
    target_duration_seconds: int | None
    estimated_selected_duration_seconds: float
    sequence: list[SequenceItem]


@dataclass(slots=True)
class ProjectResult:
    context: ProjectContext
    raw_segments: list[TranscriptSegment]
    normalized_segments: list[TranscriptSegment]
    thought_blocks: list[ThoughtBlock] = field(default_factory=list)
    scored_blocks: list[ScoredBlock] = field(default_factory=list)
    selected_edit: SelectedEdit | None = None
    alternates: list[SequenceItem] = field(default_factory=list)
    pickup_suggestions: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
