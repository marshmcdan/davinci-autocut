from __future__ import annotations

from paperedit.models import EditorialMode, ScoredBlock, SelectedEdit, SequenceItem
from paperedit.text_utils import jaccard_similarity


ROLE_ORDER = ["hook", "setup", "expansion", "payoff", "closing"]


def build_selected_edit(
    scored_blocks: list[ScoredBlock],
    project_name: str,
    source_video: str,
    mode: EditorialMode,
    target_duration: int | None,
    max_alternates: int = 3,
) -> tuple[SelectedEdit, list[SequenceItem], list[str]]:
    if not scored_blocks:
        raise ValueError("Cannot build a selected edit without scored blocks.")

    target_seconds = target_duration or max(45, int(sum(item.block.duration for item in scored_blocks) * 0.45))
    selected: list[tuple[str, ScoredBlock]] = []
    selected_ids: set[str] = set()

    hook = pick_role_candidate(scored_blocks, "hook", selected_ids)
    if hook is not None:
        selected.append(("hook", hook))
        selected_ids.add(hook.block.block_id)

    setup = pick_role_candidate(scored_blocks, "setup", selected_ids)
    if setup is not None:
        selected.append(("setup", setup))
        selected_ids.add(setup.block.block_id)

    desired_expansions = 1 if target_seconds <= 90 else 2 if target_seconds <= 180 else 3
    for candidate in rank_expansions(scored_blocks, selected_ids):
        if len([role for role, _ in selected if role == "expansion"]) >= desired_expansions:
            break
        if is_too_similar(candidate, [block for _, block in selected]):
            continue
        if selected_duration(selected) + candidate.block.duration <= target_seconds * 1.12 or len(selected) < 2:
            selected.append(("expansion", candidate))
            selected_ids.add(candidate.block.block_id)

    closing = pick_role_candidate(scored_blocks, "closing", selected_ids)
    if closing is not None:
        selected.append(("closing", closing))
        selected_ids.add(closing.block.block_id)

    if not selected:
        fallback = max(scored_blocks, key=lambda item: item.scores.composite_score)
        selected.append(("hook", fallback))
        selected_ids.add(fallback.block.block_id)

    selected = prune_to_target(selected, target_seconds)
    selected_items = [
        make_sequence_item(order=index, role=role, scored_block=scored_block)
        for index, (role, scored_block) in enumerate(selected, start=1)
    ]
    alternates = [
        make_sequence_item(order=index, role="alternate", scored_block=scored_block)
        for index, scored_block in enumerate(rank_expansions(scored_blocks, selected_ids)[:max_alternates], start=1)
    ]
    pickup_suggestions = build_pickup_suggestions(selected, target_seconds, mode)
    selected_edit = SelectedEdit(
        project_name=project_name,
        source_video=source_video,
        editorial_mode=mode.value,
        target_duration_seconds=target_seconds,
        estimated_selected_duration_seconds=sum(item.duration for item in selected_items),
        sequence=selected_items,
    )
    return selected_edit, alternates, pickup_suggestions


def pick_role_candidate(
    scored_blocks: list[ScoredBlock],
    role: str,
    excluded_ids: set[str],
) -> ScoredBlock | None:
    candidates: list[tuple[float, ScoredBlock]] = []
    total = max(1, len(scored_blocks) - 1)
    for index, scored_block in enumerate(scored_blocks):
        if scored_block.block.block_id in excluded_ids:
            continue
        position = index / total
        score = role_score(role, scored_block, position)
        candidates.append((score, scored_block))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0], reverse=True)
    return candidates[0][1]


def rank_expansions(scored_blocks: list[ScoredBlock], excluded_ids: set[str]) -> list[ScoredBlock]:
    ranked = [
        scored_block
        for scored_block in sorted(
            scored_blocks,
            key=lambda item: (
                item.scores.composite_score * 0.8
                + item.scores.relevance * 0.1
                + item.scores.originality * 0.1
            ),
            reverse=True,
        )
        if scored_block.block.block_id not in excluded_ids
    ]
    return ranked


def role_score(role: str, scored_block: ScoredBlock, position: float) -> float:
    scores = scored_block.scores
    if role == "hook":
        return scores.hook_potential * 0.6 + scores.composite_score * 0.25 + (1.0 - abs(position - 0.15)) * 0.15
    if role == "setup":
        return scores.relevance * 0.5 + scores.clarity * 0.3 + (1.0 - position) * 0.2
    if role == "closing":
        return scores.closing_potential * 0.55 + scores.relevance * 0.2 + position * 0.25
    return scores.composite_score


def prune_to_target(selected: list[tuple[str, ScoredBlock]], target_seconds: int) -> list[tuple[str, ScoredBlock]]:
    pruned = list(selected)
    while selected_duration(pruned) > target_seconds * 1.05:
        removable_index = lowest_value_removable_index(pruned)
        if removable_index is None:
            break
        pruned.pop(removable_index)
    return pruned


def lowest_value_removable_index(selected: list[tuple[str, ScoredBlock]]) -> int | None:
    removable: list[tuple[float, int]] = []
    for index, (role, scored_block) in enumerate(selected):
        if role not in {"setup", "expansion", "payoff"}:
            continue
        value = scored_block.scores.composite_score / max(1.0, scored_block.block.duration)
        removable.append((value, index))
    if not removable:
        return None
    removable.sort()
    return removable[0][1]


def selected_duration(selected: list[tuple[str, ScoredBlock]]) -> float:
    return sum(scored_block.block.duration for _, scored_block in selected)


def is_too_similar(candidate: ScoredBlock, selected_blocks: list[ScoredBlock]) -> bool:
    return any(jaccard_similarity(candidate.block.text, block.block.text) >= 0.65 for block in selected_blocks)


def make_sequence_item(order: int, role: str, scored_block: ScoredBlock) -> SequenceItem:
    return SequenceItem(
        order=order,
        role=role,
        block_id=scored_block.block.block_id,
        segment_ids=list(scored_block.block.segment_ids),
        start=scored_block.block.start,
        end=scored_block.block.end,
        text=scored_block.block.text,
        confidence=None,
    )


def build_pickup_suggestions(
    selected: list[tuple[str, ScoredBlock]],
    target_seconds: int,
    mode: EditorialMode,
) -> list[str]:
    suggestions: list[str] = []
    roles = {role: scored_block for role, scored_block in selected}
    if "hook" not in roles or roles["hook"].scores.hook_potential < 0.45:
        suggestions.append("Consider recording a cleaner opening line that states the core idea faster.")
    if "closing" not in roles or roles["closing"].scores.closing_potential < 0.45:
        suggestions.append("Consider recording a clearer closing thought that lands the takeaway in one sentence.")
    if selected_duration(selected) < target_seconds * 0.65:
        suggestions.append("The current selection runs short of the target duration; an extra development block could help bridge the gap.")
    if mode == EditorialMode.LOGICAL and any(item.scores.clarity < 0.45 for _, item in selected):
        suggestions.append("One or more chosen blocks are structurally loose; a more explicit thesis statement would improve the logical mode.")
    return suggestions
