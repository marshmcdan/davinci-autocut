from __future__ import annotations

from paperedit.models import BlockScores, EditorialMode, ScoredBlock, ThoughtBlock
from paperedit.text_utils import jaccard_similarity, tokenize


THESIS_MARKERS = {
    "because",
    "important",
    "matters",
    "point",
    "reason",
    "truth",
    "why",
}

HOOK_MARKERS = {
    "actually",
    "everyone",
    "listen",
    "look",
    "nobody",
    "problem",
    "secret",
    "truth",
    "why",
}

CLOSING_MARKERS = {
    "finally",
    "remember",
    "so",
    "that",
    "therefore",
    "why",
}

EMOTION_WORDS = {
    "afraid",
    "angry",
    "beautiful",
    "brutal",
    "fear",
    "hope",
    "hurt",
    "love",
    "pain",
    "stupid",
    "wild",
}

FILLER_WORDS = {
    "basically",
    "just",
    "kind",
    "kinda",
    "like",
    "literally",
    "really",
    "sort",
    "stuff",
    "thing",
    "um",
    "uh",
    "you",
    "know",
}

MODE_WEIGHTS = {
    EditorialMode.RAW: {
        "clarity": 1.0,
        "relevance": 1.0,
        "originality": 1.0,
        "emotional_force": 1.2,
        "hook_potential": 1.0,
        "closing_potential": 1.0,
        "redundancy_penalty": 0.7,
    },
    EditorialMode.CONCISE: {
        "clarity": 1.3,
        "relevance": 1.2,
        "originality": 0.9,
        "emotional_force": 1.0,
        "hook_potential": 1.1,
        "closing_potential": 1.0,
        "redundancy_penalty": 1.5,
    },
    EditorialMode.LOGICAL: {
        "clarity": 1.4,
        "relevance": 1.4,
        "originality": 1.0,
        "emotional_force": 0.9,
        "hook_potential": 1.0,
        "closing_potential": 1.1,
        "redundancy_penalty": 1.2,
    },
    EditorialMode.PUNCHY: {
        "clarity": 1.0,
        "relevance": 1.0,
        "originality": 1.0,
        "emotional_force": 1.3,
        "hook_potential": 1.6,
        "closing_potential": 0.9,
        "redundancy_penalty": 1.1,
    },
    EditorialMode.PHILOSOPHICAL: {
        "clarity": 1.0,
        "relevance": 1.1,
        "originality": 1.2,
        "emotional_force": 1.1,
        "hook_potential": 0.9,
        "closing_potential": 1.2,
        "redundancy_penalty": 0.9,
    },
}


def score_thought_blocks(blocks: list[ThoughtBlock], mode: EditorialMode) -> list[ScoredBlock]:
    if not blocks:
        return []

    seen_texts: list[str] = []
    scored: list[ScoredBlock] = []
    weights = MODE_WEIGHTS[mode]
    positive_weight_total = sum(value for key, value in weights.items() if key != "redundancy_penalty")

    for block in blocks:
        tokens = tokenize(block.text)
        informative = [token for token in tokens if token not in FILLER_WORDS]
        word_count = len(tokens)
        informative_count = len(informative)
        unique_ratio = len(set(informative)) / max(1, informative_count)
        filler_ratio = sum(1 for token in tokens if token in FILLER_WORDS) / max(1, word_count)
        thesis_hits = count_hits(tokens, THESIS_MARKERS)
        hook_hits = count_hits(tokens, HOOK_MARKERS)
        closing_hits = count_hits(tokens, CLOSING_MARKERS)
        emotion_hits = count_hits(tokens, EMOTION_WORDS)
        question_bonus = 0.12 if "?" in block.text else 0.0
        exclamation_bonus = 0.08 if "!" in block.text else 0.0
        punctuation_bonus = 0.06 if any(char in block.text for char in ".?!") else 0.0
        ideal_length_bonus = clamp(1.0 - abs(word_count - 28) / 36.0)

        clarity = clamp(0.35 + ideal_length_bonus * 0.35 + punctuation_bonus - filler_ratio * 0.35)
        relevance = clamp(0.25 + thesis_hits * 0.18 + min(0.22, informative_count / 90.0))
        originality = clamp(0.25 + unique_ratio * 0.65)
        emotional_force = clamp(0.15 + emotion_hits * 0.18 + question_bonus + exclamation_bonus)
        hook_potential = clamp(0.18 + hook_hits * 0.18 + question_bonus + exclamation_bonus + (0.16 if word_count <= 26 else 0.0))
        closing_potential = clamp(0.12 + closing_hits * 0.22 + thesis_hits * 0.08 + punctuation_bonus)
        redundancy_penalty = max((jaccard_similarity(block.text, earlier) for earlier in seen_texts), default=0.0)

        positive_score = (
            clarity * weights["clarity"]
            + relevance * weights["relevance"]
            + originality * weights["originality"]
            + emotional_force * weights["emotional_force"]
            + hook_potential * weights["hook_potential"]
            + closing_potential * weights["closing_potential"]
        )
        composite_score = clamp((positive_score - (redundancy_penalty * weights["redundancy_penalty"])) / positive_weight_total)

        rationale_bits = []
        if hook_potential >= 0.65:
            rationale_bits.append("strong opener")
        if relevance >= 0.65:
            rationale_bits.append("clear thesis signal")
        if emotional_force >= 0.55:
            rationale_bits.append("high emotional charge")
        if originality >= 0.7:
            rationale_bits.append("distinct language")
        if not rationale_bits:
            rationale_bits.append("balanced candidate")

        scored.append(
            ScoredBlock(
                block=block,
                scores=BlockScores(
                    clarity=clarity,
                    relevance=relevance,
                    originality=originality,
                    emotional_force=emotional_force,
                    hook_potential=hook_potential,
                    closing_potential=closing_potential,
                    redundancy_penalty=redundancy_penalty,
                    composite_score=composite_score,
                ),
                rationale=", ".join(rationale_bits),
            )
        )
        seen_texts.append(block.text)

    return scored


def count_hits(tokens: list[str], terms: set[str]) -> float:
    return min(1.0, sum(1 for token in tokens if token in terms) / max(1, len(tokens)))


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))
