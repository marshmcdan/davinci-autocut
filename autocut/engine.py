from __future__ import annotations

import math
import random
from collections import defaultdict

from autocut.models import ActionMode, EditPlan, OrderMode, PlannedSlice, Settings, SourceClip


def frames_from_seconds(seconds: float, fps: float) -> int:
    return max(1, int(round(float(seconds) * float(fps))))


def seconds_from_frames(frames: int, fps: float) -> float:
    if fps <= 0:
        return 0.0
    return float(frames) / float(fps)


def distribute_evenly(total_frames: int, count: int) -> list[int]:
    count = max(1, int(count))
    total_frames = max(0, int(total_frames))
    base = total_frames // count
    remainder = total_frames % count
    return [base + (1 if idx < remainder else 0) for idx in range(count)]


def round_weights_to_total(weights: list[float], total_frames: int) -> list[int]:
    if total_frames <= 0 or not weights:
        return []

    total_weight = sum(weights)
    if total_weight <= 0:
        return distribute_evenly(total_frames, len(weights))

    scaled = [(weight / total_weight) * total_frames for weight in weights]
    floors = [max(1, int(math.floor(value))) for value in scaled]
    current_total = sum(floors)

    if current_total < total_frames:
        fractions = sorted(
            ((scaled[idx] - math.floor(scaled[idx]), idx) for idx in range(len(scaled))),
            reverse=True,
        )
        need = total_frames - current_total
        pos = 0
        while need > 0 and fractions:
            _, idx = fractions[pos % len(fractions)]
            floors[idx] += 1
            need -= 1
            pos += 1
    elif current_total > total_frames:
        fractions = sorted(
            ((scaled[idx] - math.floor(scaled[idx]), idx) for idx in range(len(scaled)))
        )
        extra = current_total - total_frames
        pos = 0
        while extra > 0 and fractions:
            _, idx = fractions[pos % len(fractions)]
            if floors[idx] > 1:
                floors[idx] -= 1
                extra -= 1
            pos += 1
            if pos > len(fractions) * 4 and extra > 0:
                for idx in range(len(floors) - 1, -1, -1):
                    if extra <= 0:
                        break
                    if floors[idx] > 1:
                        floors[idx] -= 1
                        extra -= 1
                break

    delta = total_frames - sum(floors)
    if delta != 0 and floors:
        floors[-1] = max(1, floors[-1] + delta)

    return floors


def build_linear_ramp_durations(total_frames: int, start_frames: int, end_frames: int) -> list[int]:
    total_frames = max(0, int(total_frames))
    start_frames = max(1, int(start_frames))
    end_frames = max(1, int(end_frames))

    if total_frames <= 0:
        return []
    if total_frames <= min(start_frames, end_frames):
        return [total_frames]

    average = max(1.0, (start_frames + end_frames) / 2.0)
    guess = max(1, int(round(total_frames / average)))
    min_count = 1
    max_count = max(min_count, min(total_frames, guess + 60))
    start_count = max(min_count, guess - 60)

    best: list[int] | None = None
    best_score: tuple[float, int] | None = None

    for count in range(start_count, max_count + 1):
        if count == 1:
            raw = [float(max(start_frames, end_frames))]
        else:
            raw = [
                float(start_frames) + ((float(end_frames) - float(start_frames)) * idx / (count - 1))
                for idx in range(count)
            ]
        durations = round_weights_to_total(raw, total_frames)
        if not durations:
            continue
        score = (
            abs(durations[0] - start_frames)
            + abs(durations[-1] - end_frames)
            + abs(count - guess) * 0.25,
            count,
        )
        if best_score is None or score < best_score:
            best = durations
            best_score = score

    return best or [total_frames]


def make_plan(settings: Settings, source_clips: list[SourceClip], fps: float) -> EditPlan:
    normalized = settings.normalized()
    plan = EditPlan(
        action_mode=normalized.action_mode,
        fps=float(fps),
        settings_snapshot=normalized.to_dict(),
        source_count=len(source_clips),
    )

    if fps <= 0:
        plan.errors.append("Timeline FPS is invalid.")
        return plan

    if not source_clips:
        plan.errors.append("No usable source clips were found for the selected source.")
        return plan

    try:
        if normalized.action_mode == ActionMode.NARRATIVE:
            plan.slices.extend(build_narrative_slices(normalized, source_clips, fps))
        elif normalized.action_mode == ActionMode.SHUFFLE_ASSEMBLY:
            plan.slices.extend(build_shuffle_slices(normalized, source_clips, fps))
        elif normalized.action_mode == ActionMode.FIXED_LENGTH:
            plan.slices.extend(build_fixed_length_slices(normalized, source_clips, fps))
        else:
            plan.errors.append(f"Unsupported action mode: {normalized.action_mode.value}")
    except ValueError as exc:
        plan.errors.append(str(exc))

    return plan


def build_narrative_slices(settings: Settings, source_clips: list[SourceClip], fps: float) -> list[PlannedSlice]:
    target_frames = frames_from_seconds(settings.target_seconds, fps)
    intro_frames = max(0, int(round(settings.intro_seconds * fps)))
    final_frames = max(0, int(round(settings.final_seconds * fps)))
    ramp_budget = target_frames - intro_frames - final_frames

    if ramp_budget < 0:
        raise ValueError("Target length is shorter than intro plus final hold.")

    intro_durations = [value for value in distribute_evenly(intro_frames, settings.intro_slices) if value > 0]
    ramp_durations = build_linear_ramp_durations(
        ramp_budget,
        frames_from_seconds(settings.ramp_start_seconds, fps),
        frames_from_seconds(settings.ramp_end_seconds, fps),
    )
    final_durations = [final_frames] if final_frames > 0 else []
    desired_durations = intro_durations + ramp_durations + final_durations

    if not desired_durations:
        raise ValueError("The current settings do not produce any slices.")

    return plan_progressive_slices(settings, source_clips, desired_durations, fps)


def build_shuffle_slices(settings: Settings, source_clips: list[SourceClip], fps: float) -> list[PlannedSlice]:
    rng = random.Random(settings.seed)
    section_frames = frames_from_seconds(settings.section_seconds, fps)
    ordered = order_source_clips(source_clips, OrderMode.SHUFFLE, rng)
    slices: list[PlannedSlice] = []
    record_frame = 0

    for clip in ordered:
        remaining = section_frames - record_frame
        if remaining <= 0:
            break
        if clip.available_frames <= 0:
            continue

        use_length = min(clip.available_frames, remaining)
        if use_length <= 0:
            continue
        start_frame = pick_random_window_start(clip, use_length, rng)
        slices.append(
            PlannedSlice(
                source_id=clip.source_id,
                clip_name=clip.name,
                media_pool_item=clip.media_pool_item,
                start_frame=start_frame,
                end_frame=start_frame + use_length,
                record_frame=record_frame,
                note="shuffle",
            )
        )
        record_frame += use_length

    if record_frame != section_frames:
        raise ValueError("Not enough usable footage to fill the requested section exactly.")

    return slices


def build_fixed_length_slices(settings: Settings, source_clips: list[SourceClip], fps: float) -> list[PlannedSlice]:
    rng = random.Random(settings.seed)
    section_frames = frames_from_seconds(settings.section_seconds, fps)
    slice_frames = frames_from_seconds(settings.fixed_slice_seconds, fps)
    ordered = order_source_clips(source_clips, settings.order_mode, rng)

    full_slices = section_frames // slice_frames
    remainder = section_frames % slice_frames
    durations = [slice_frames] * full_slices
    if remainder:
        durations.append(remainder)

    if len(durations) > len(ordered):
        raise ValueError("Not enough source clips to build the requested fixed-length section.")

    record_frame = 0
    slices: list[PlannedSlice] = []

    for clip, desired in zip(ordered, durations):
        if clip.available_frames < desired:
            raise ValueError(f'Clip "{clip.name}" is too short for the requested fixed slice length.')
        start_frame = pick_random_window_start(clip, desired, rng)
        slices.append(
            PlannedSlice(
                source_id=clip.source_id,
                clip_name=clip.name,
                media_pool_item=clip.media_pool_item,
                start_frame=start_frame,
                end_frame=start_frame + desired,
                record_frame=record_frame,
                note="fixed",
            )
        )
        record_frame += desired

    return slices


def order_source_clips(source_clips: list[SourceClip], order_mode: OrderMode, rng: random.Random) -> list[SourceClip]:
    ordered = list(source_clips)
    if order_mode == OrderMode.SHUFFLE:
        rng.shuffle(ordered)
        return ordered
    return sorted(ordered, key=lambda clip: clip.sort_key)


def pick_random_window_start(source_clip: SourceClip, desired_frames: int, rng: random.Random) -> int:
    max_start = int(source_clip.source_end_frame) - int(desired_frames)
    if max_start <= source_clip.source_start_frame:
        return int(source_clip.source_start_frame)
    return rng.randint(int(source_clip.source_start_frame), int(max_start))


def plan_progressive_slices(
    settings: Settings,
    source_clips: list[SourceClip],
    desired_durations: list[int],
    fps: float,
) -> list[PlannedSlice]:
    rng = random.Random(settings.seed)
    ordered = order_source_clips(source_clips, settings.order_mode, rng)
    min_skip = int(round(settings.min_skip_seconds * fps))
    max_skip = int(round(settings.max_skip_seconds * fps))
    min_jump = int(round(settings.min_jump_seconds * fps))
    max_jump = int(round(settings.max_jump_seconds * fps))

    cursors: dict[str, int] = {}
    use_count: dict[str, int] = defaultdict(int)
    clip_index = 0
    record_frame = 0
    planned: list[PlannedSlice] = []

    def initial_cursor(source_clip: SourceClip, desired_frames: int) -> int:
        available = max(0, source_clip.available_frames - desired_frames)
        if available <= 0:
            return int(source_clip.source_start_frame)
        front_bias = int(round(available * 0.2))
        return int(source_clip.source_start_frame) + rng.randint(0, max(0, front_bias))

    for desired in desired_durations:
        placed = False
        while clip_index < len(ordered):
            clip = ordered[clip_index]
            if clip.available_frames <= 0:
                clip_index += 1
                continue
            if use_count[clip.source_id] >= settings.max_slices_per_clip:
                clip_index += 1
                continue
            if clip.available_frames < desired:
                clip_index += 1
                continue

            if clip.source_id not in cursors:
                cursors[clip.source_id] = initial_cursor(clip, desired)

            tiny_skip = rng.randint(min_skip, max_skip) if max_skip >= min_skip else min_skip
            jump = rng.randint(min_jump, max_jump) if max_jump >= min_jump else min_jump
            max_start = int(clip.source_end_frame) - int(desired)
            start_frame = min(max_start, cursors[clip.source_id] + tiny_skip + jump)
            start_frame = max(int(clip.source_start_frame), int(start_frame))

            if start_frame + desired > clip.source_end_frame:
                clip_index += 1
                continue

            end_frame = start_frame + desired
            cursors[clip.source_id] = end_frame
            use_count[clip.source_id] += 1
            planned.append(
                PlannedSlice(
                    source_id=clip.source_id,
                    clip_name=clip.name,
                    media_pool_item=clip.media_pool_item,
                    start_frame=start_frame,
                    end_frame=end_frame,
                    record_frame=record_frame,
                    note="narrative",
                )
            )
            record_frame += desired
            if use_count[clip.source_id] >= settings.max_slices_per_clip:
                clip_index += 1
            placed = True
            break

        if not placed:
            raise ValueError("The current clip pool cannot satisfy the requested narrative cut exactly.")

    return planned
