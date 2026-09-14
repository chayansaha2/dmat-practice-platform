"""
Visual Similarity Validator
===========================

Purpose
-------
Detect Figure Sequence questions that are visually too similar,
even when their exact and structural fingerprints are different.

This module is ANALYSIS ONLY.

It does not modify:
    - the question bank
    - generator.py
    - pattern_factory.py
    - pipeline.py

It analyzes the current JSONL bank and reports suspiciously
similar question pairs.

The validator uses the actual Figure attributes stored in
sequence_figures and answer_figure.

Similarity considers:
    - shape
    - colour
    - rotation
    - size
    - orientation
    - position
    - sequence transitions
    - answer figure

This is intentionally conservative. A high similarity score means
"these questions deserve human/automated review", not automatically
"these questions are duplicates".
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json
import math


# ============================================================
# CONFIGURATION
# ============================================================

CURRENT_DIR = Path(__file__).resolve().parent

DEFAULT_BANK_PATH = (
    CURRENT_DIR
    / "data"
    / "figure_sequence_bank.jsonl"
)


# ------------------------------------------------------------
# Similarity thresholds
# ------------------------------------------------------------

# Questions above this score are reported as suspicious.
#
# 1.00 = visually identical
# 0.90+ = extremely similar
# 0.80+ = strongly similar
# 0.70+ = moderately similar
#
# We use 0.90 as the default review threshold.
REVIEW_THRESHOLD = 0.90

# Very high similarity.
AUTO_DUPLICATE_THRESHOLD = 0.97


# ============================================================
# ATTRIBUTE WEIGHTS
# ============================================================

ATTRIBUTE_WEIGHTS = {
    "shape": 1.00,
    "colour": 0.90,
    "rotation": 0.75,
    "size": 0.65,
    "orientation": 0.90,
    "position": 0.85,
}


# ============================================================
# FIGURE NORMALIZATION
# ============================================================

def normalize_figure(figure: Any) -> dict:
    """
    Convert a Figure-like object or dictionary into a
    predictable dictionary.

    Supports:
        - serialized dictionaries
        - dataclass-like objects
    """

    if isinstance(figure, dict):
        return {
            "shape": figure.get("shape"),
            "colour": figure.get("colour"),
            "rotation": figure.get("rotation", 0),
            "size": figure.get("size", 1),
            "orientation": figure.get("orientation"),
            "x": figure.get("x"),
            "y": figure.get("y"),
        }

    return {
        "shape": getattr(figure, "shape", None),
        "colour": getattr(figure, "colour", None),
        "rotation": getattr(figure, "rotation", 0),
        "size": getattr(figure, "size", 1),
        "orientation": getattr(
            figure,
            "orientation",
            None,
        ),
        "x": getattr(figure, "x", None),
        "y": getattr(figure, "y", None),
    }


# ============================================================
# FIGURE SIGNATURE
# ============================================================

def figure_signature(figure: Any) -> tuple:
    """
    Create a normalized visual signature.
    """

    f = normalize_figure(figure)

    return (
        f["shape"],
        f["colour"],
        f["rotation"],
        f["size"],
        f["orientation"],
        f["x"],
        f["y"],
    )


# ============================================================
# SINGLE ATTRIBUTE SIMILARITY
# ============================================================

def categorical_similarity(
    value_a: Any,
    value_b: Any,
) -> float:
    """
    Exact categorical similarity.

    Returns:
        1.0 -> same
        0.0 -> different
    """

    return 1.0 if value_a == value_b else 0.0


def numeric_similarity(
    value_a: Any,
    value_b: Any,
    max_difference: float,
) -> float:
    """
    Similarity for numeric attributes.

    Returns a value between 0 and 1.
    """

    try:
        a = float(value_a)
        b = float(value_b)
    except (TypeError, ValueError):
        return 0.0

    if max_difference <= 0:
        return 1.0 if a == b else 0.0

    difference = abs(a - b)

    return max(
        0.0,
        1.0 - (
            difference / max_difference
        ),
    )


# ============================================================
# FIGURE SIMILARITY
# ============================================================

def compare_figures(
    figure_a: Any,
    figure_b: Any,
) -> float:
    """
    Calculate visual similarity between two figures.

    Result:
        0.0 -> completely different
        1.0 -> visually identical
    """

    a = normalize_figure(figure_a)
    b = normalize_figure(figure_b)

    weighted_score = 0.0
    total_weight = 0.0

    # --------------------------------------------------------
    # Shape
    # --------------------------------------------------------

    weight = ATTRIBUTE_WEIGHTS["shape"]

    weighted_score += (
        categorical_similarity(
            a["shape"],
            b["shape"],
        )
        * weight
    )

    total_weight += weight

    # --------------------------------------------------------
    # Colour
    # --------------------------------------------------------

    weight = ATTRIBUTE_WEIGHTS["colour"]

    weighted_score += (
        categorical_similarity(
            a["colour"],
            b["colour"],
        )
        * weight
    )

    total_weight += weight

    # --------------------------------------------------------
    # Rotation
    # --------------------------------------------------------

    weight = ATTRIBUTE_WEIGHTS["rotation"]

    weighted_score += (
        numeric_similarity(
            a["rotation"],
            b["rotation"],
            180.0,
        )
        * weight
    )

    total_weight += weight

    # --------------------------------------------------------
    # Size
    # --------------------------------------------------------

    weight = ATTRIBUTE_WEIGHTS["size"]

    weighted_score += (
        numeric_similarity(
            a["size"],
            b["size"],
            2.0,
        )
        * weight
    )

    total_weight += weight

    # --------------------------------------------------------
    # Orientation
    # --------------------------------------------------------

    weight = ATTRIBUTE_WEIGHTS["orientation"]

    weighted_score += (
        categorical_similarity(
            a["orientation"],
            b["orientation"],
        )
        * weight
    )

    total_weight += weight

    # --------------------------------------------------------
    # Position
    # --------------------------------------------------------

    weight = ATTRIBUTE_WEIGHTS["position"]

    position_a_valid = (
        a["x"] is not None
        and a["y"] is not None
    )

    position_b_valid = (
        b["x"] is not None
        and b["y"] is not None
    )

    if position_a_valid and position_b_valid:

        dx = abs(
            float(a["x"])
            - float(b["x"])
        )

        dy = abs(
            float(a["y"])
            - float(b["y"])
        )

        distance = math.sqrt(
            dx * dx
            + dy * dy
        )

        # Maximum distance in a 5x5 grid.
        max_distance = math.sqrt(32.0)

        position_score = max(
            0.0,
            1.0 - (
                distance / max_distance
            ),
        )

    else:
        position_score = 0.0

    weighted_score += (
        position_score * weight
    )

    total_weight += weight

    if total_weight == 0:
        return 0.0

    return weighted_score / total_weight


# ============================================================
# SEQUENCE SIMILARITY
# ============================================================

def compare_sequences(
    sequence_a: list[Any],
    sequence_b: list[Any],
) -> float:
    """
    Compare two figure sequences.

    Sequences are compared position-by-position.

    If lengths differ, the comparison uses the common
    positions and applies a length penalty.
    """

    if not sequence_a or not sequence_b:
        return 0.0

    common_length = min(
        len(sequence_a),
        len(sequence_b),
    )

    scores = []

    for index in range(common_length):

        score = compare_figures(
            sequence_a[index],
            sequence_b[index],
        )

        scores.append(score)

    if not scores:
        return 0.0

    base_score = (
        sum(scores)
        / len(scores)
    )

    # Penalize different sequence lengths.
    length_difference = abs(
        len(sequence_a)
        - len(sequence_b)
    )

    max_length = max(
        len(sequence_a),
        len(sequence_b),
    )

    if max_length > 0:

        length_penalty = (
            length_difference
            / max_length
        )

    else:
        length_penalty = 0.0

    return max(
        0.0,
        base_score
        * (1.0 - 0.25 * length_penalty),
    )


# ============================================================
# TRANSITION SIMILARITY
# ============================================================

def get_transition(
    figure_a: Any,
    figure_b: Any,
) -> dict:
    """
    Extract the visual transition between two figures.

    This helps distinguish questions where the individual
    figures look similar but the actual movement/rule differs.
    """

    a = normalize_figure(figure_a)
    b = normalize_figure(figure_b)

    # Position change
    if (
        a["x"] is not None
        and a["y"] is not None
        and b["x"] is not None
        and b["y"] is not None
    ):

        dx = (
            b["x"]
            - a["x"]
        )

        dy = (
            b["y"]
            - a["y"]
        )

    else:
        dx = None
        dy = None

    # Rotation change
    rotation_change = None

    if (
        a["rotation"] is not None
        and b["rotation"] is not None
    ):

        rotation_change = (
            b["rotation"]
            - a["rotation"]
        ) % 360

    # Colour change
    colour_changed = (
        a["colour"]
        != b["colour"]
    )

    # Shape change
    shape_changed = (
        a["shape"]
        != b["shape"]
    )

    # Orientation change
    orientation_changed = (
        a["orientation"]
        != b["orientation"]
    )

    # Size change
    size_changed = (
        a["size"]
        != b["size"]
    )

    return {
        "dx": dx,
        "dy": dy,
        "rotation_change": rotation_change,
        "colour_changed": colour_changed,
        "shape_changed": shape_changed,
        "orientation_changed": orientation_changed,
        "size_changed": size_changed,
    }


def compare_transitions(
    sequence_a: list[Any],
    sequence_b: list[Any],
) -> float:
    """
    Compare transitions between two sequences.
    """

    if (
        len(sequence_a) < 2
        or len(sequence_b) < 2
    ):
        return 0.0

    transition_count = min(
        len(sequence_a) - 1,
        len(sequence_b) - 1,
    )

    scores = []

    for index in range(transition_count):

        transition_a = get_transition(
            sequence_a[index],
            sequence_a[index + 1],
        )

        transition_b = get_transition(
            sequence_b[index],
            sequence_b[index + 1],
        )

        local_scores = []

        # ----------------------------------------------------
        # Movement
        # ----------------------------------------------------

        if (
            transition_a["dx"] is not None
            and transition_b["dx"] is not None
        ):

            movement_score = (
                1.0
                if (
                    transition_a["dx"]
                    == transition_b["dx"]
                    and transition_a["dy"]
                    == transition_b["dy"]
                )
                else 0.0
            )

            local_scores.append(
                movement_score
            )

        # ----------------------------------------------------
        # Rotation
        # ----------------------------------------------------

        if (
            transition_a["rotation_change"]
            is not None
            and transition_b["rotation_change"]
            is not None
        ):

            rotation_score = (
                1.0
                if (
                    transition_a[
                        "rotation_change"
                    ]
                    == transition_b[
                        "rotation_change"
                    ]
                )
                else 0.0
            )

            local_scores.append(
                rotation_score
            )

        # ----------------------------------------------------
        # Colour
        # ----------------------------------------------------

        local_scores.append(
            1.0
            if (
                transition_a[
                    "colour_changed"
                ]
                == transition_b[
                    "colour_changed"
                ]
            )
            else 0.0
        )

        # ----------------------------------------------------
        # Shape
        # ----------------------------------------------------

        local_scores.append(
            1.0
            if (
                transition_a[
                    "shape_changed"
                ]
                == transition_b[
                    "shape_changed"
                ]
            )
            else 0.0
        )

        # ----------------------------------------------------
        # Orientation
        # ----------------------------------------------------

        local_scores.append(
            1.0
            if (
                transition_a[
                    "orientation_changed"
                ]
                == transition_b[
                    "orientation_changed"
                ]
            )
            else 0.0
        )

        # ----------------------------------------------------
        # Size
        # ----------------------------------------------------

        local_scores.append(
            1.0
            if (
                transition_a[
                    "size_changed"
                ]
                == transition_b[
                    "size_changed"
                ]
            )
            else 0.0
        )

        if local_scores:

            scores.append(
                sum(local_scores)
                / len(local_scores)
            )

    if not scores:
        return 0.0

    return (
        sum(scores)
        / len(scores)
    )


# ============================================================
# QUESTION EXTRACTION
# ============================================================

def get_sequence_from_question(
    question: dict,
) -> list[Any]:
    """
    Extract sequence figures from a question.

    The bank stores serialized Figure objects under
    sequence_figures.
    """

    sequence = question.get(
        "sequence_figures",
        [],
    )

    if not isinstance(sequence, list):
        return []

    return sequence


def get_answer_from_question(
    question: dict,
) -> Any:
    """
    Extract the answer figure.
    """

    return question.get(
        "answer_figure"
    )


# ============================================================
# QUESTION SIMILARITY
# ============================================================

def compare_questions(
    question_a: dict,
    question_b: dict,
) -> float:
    """
    Calculate overall visual similarity between two questions.

    The score combines:

        1. Sequence figure similarity
        2. Transition similarity
        3. Answer figure similarity

    """

    sequence_a = (
        get_sequence_from_question(
            question_a
        )
    )

    sequence_b = (
        get_sequence_from_question(
            question_b
        )
    )

    answer_a = (
        get_answer_from_question(
            question_a
        )
    )

    answer_b = (
        get_answer_from_question(
            question_b
        )
    )

    sequence_score = (
        compare_sequences(
            sequence_a,
            sequence_b,
        )
    )

    transition_score = (
        compare_transitions(
            sequence_a,
            sequence_b,
        )
    )

    answer_score = 0.0

    if (
        answer_a is not None
        and answer_b is not None
    ):

        answer_score = (
            compare_figures(
                answer_a,
                answer_b,
            )
        )

    # --------------------------------------------------------
    # Weighted overall score
    # --------------------------------------------------------

    score = (
        sequence_score * 0.50
        + transition_score * 0.30
        + answer_score * 0.20
    )

    return round(
        max(
            0.0,
            min(
                score,
                1.0,
            ),
        ),
        6,
    )


# ============================================================
# SIMILARITY RESULT
# ============================================================

@dataclass
class SimilarityResult:
    index_a: int
    index_b: int
    question_id_a: str
    question_id_b: str
    score: float
    family_a: str
    family_b: str
    difficulty_a: str
    difficulty_b: str

    @property
    def severity(self) -> str:

        if self.score >= AUTO_DUPLICATE_THRESHOLD:
            return "VERY_HIGH"

        if self.score >= REVIEW_THRESHOLD:
            return "HIGH"

        if self.score >= 0.80:
            return "MEDIUM"

        return "LOW"


# ============================================================
# BANK LOADER
# ============================================================

def load_bank(
    bank_path: Path,
) -> list[dict]:
    """
    Load all valid JSONL questions.
    """

    if not bank_path.exists():

        raise FileNotFoundError(
            f"Bank not found: {bank_path}"
        )

    questions = []

    with bank_path.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line_number, line in enumerate(
            file,
            start=1,
        ):

            line = line.strip()

            if not line:
                continue

            try:

                question = json.loads(
                    line
                )

            except json.JSONDecodeError as exc:

                print(
                    f"WARNING: Invalid JSON "
                    f"at line {line_number}: "
                    f"{exc}"
                )

                continue

            if not isinstance(
                question,
                dict,
            ):
                continue

            questions.append(
                question
            )

    return questions


# ============================================================
# PAIRWISE ANALYSIS
# ============================================================

def analyze_bank(
    questions: list[dict],
    *,
    threshold: float = REVIEW_THRESHOLD,
) -> list[SimilarityResult]:
    """
    Compare every question against every other question.

    For 100 questions this means:

        100 * 99 / 2 = 4,950 pairs

    This is completely reasonable for a small validation bank.

    For thousands of questions, a future indexed/bucketed
    similarity system should be used instead.
    """

    results: list[SimilarityResult] = []

    total = len(questions)

    for i in range(total):

        question_a = questions[i]

        for j in range(
            i + 1,
            total,
        ):

            question_b = questions[j]

            score = compare_questions(
                question_a,
                question_b,
            )

            if score >= threshold:

                results.append(
                    SimilarityResult(
                        index_a=i + 1,
                        index_b=j + 1,
                        question_id_a=str(
                            question_a.get(
                                "id",
                                f"question_{i + 1}",
                            )
                        ),
                        question_id_b=str(
                            question_b.get(
                                "id",
                                f"question_{j + 1}",
                            )
                        ),
                        score=score,
                        family_a=str(
                            question_a.get(
                                "pattern_family",
                                "unknown",
                            )
                        ),
                        family_b=str(
                            question_b.get(
                                "pattern_family",
                                "unknown",
                            )
                        ),
                        difficulty_a=str(
                            question_a.get(
                                "difficulty",
                                "unknown",
                            )
                        ),
                        difficulty_b=str(
                            question_b.get(
                                "difficulty",
                                "unknown",
                            )
                        ),
                    )
                )

    results.sort(
        key=lambda result: result.score,
        reverse=True,
    )

    return results


# ============================================================
# EXACT VISUAL SIGNATURE ANALYSIS
# ============================================================

def find_exact_visual_duplicates(
    questions: list[dict],
) -> list[list[int]]:
    """
    Find questions whose complete sequence + answer
    visual signatures are identical.

    This is stricter than normal similarity.
    """

    registry: dict[
        tuple,
        list[int]
    ] = {}

    for index, question in enumerate(
        questions,
        start=1,
    ):

        sequence = (
            get_sequence_from_question(
                question
            )
        )

        answer = (
            get_answer_from_question(
                question
            )
        )

        sequence_signature = tuple(
            figure_signature(
                figure
            )
            for figure in sequence
        )

        answer_signature = (
            figure_signature(answer)
            if answer is not None
            else None
        )

        full_signature = (
            sequence_signature,
            answer_signature,
        )

        registry.setdefault(
            full_signature,
            [],
        ).append(index)

    duplicate_groups = [
        indexes
        for indexes in registry.values()
        if len(indexes) > 1
    ]

    return duplicate_groups


# ============================================================
# FAMILY SIMILARITY SUMMARY
# ============================================================

def family_similarity_summary(
    results: list[SimilarityResult],
) -> dict[tuple[str, str], int]:
    """
    Count suspicious similarities between families.
    """

    summary: Counter[
        tuple[str, str]
    ] = Counter()

    for result in results:

        families = tuple(
            sorted(
                [
                    result.family_a,
                    result.family_b,
                ]
            )
        )

        summary[families] += 1

    return dict(summary)


# ============================================================
# REPORT
# ============================================================

def print_report(
    questions: list[dict],
    results: list[SimilarityResult],
    exact_duplicates: list[list[int]],
) -> None:

    print()
    print("=" * 68)
    print("dMAT VISUAL SIMILARITY ANALYSIS")
    print("=" * 68)

    print()
    print(
        f"Questions analyzed: {len(questions)}"
    )

    pair_count = (
        len(questions)
        * (len(questions) - 1)
        // 2
    )

    print(
        f"Pairs compared:     {pair_count}"
    )

    print()
    print("-" * 68)
    print("THRESHOLDS")
    print("-" * 68)

    print(
        f"Review threshold:       "
        f"{REVIEW_THRESHOLD:.2f}"
    )

    print(
        f"Very high threshold:    "
        f"{AUTO_DUPLICATE_THRESHOLD:.2f}"
    )

    print()
    print("-" * 68)
    print("EXACT VISUAL DUPLICATES")
    print("-" * 68)

    if exact_duplicates:

        print(
            f"Duplicate groups: "
            f"{len(exact_duplicates)}"
        )

        for group in exact_duplicates:

            print(
                "  Questions:",
                group,
            )

    else:

        print(
            "No exact visual duplicates found."
        )

    print()
    print("-" * 68)
    print("HIGH-SIMILARITY PAIRS")
    print("-" * 68)

    if results:

        print(
            f"Suspicious pairs: "
            f"{len(results)}"
        )

        print()

        display_count = min(
            len(results),
            30,
        )

        for result in results[
            :display_count
        ]:

            print(
                f"[{result.severity:<10}] "
                f"{result.score:.4f} | "
                f"Q{result.index_a:03d} "
                f"({result.family_a}) <-> "
                f"Q{result.index_b:03d} "
                f"({result.family_b})"
            )

        if len(results) > display_count:

            print()
            print(
                f"... "
                f"{len(results) - display_count} "
                f"additional pairs not displayed."
            )

    else:

        print(
            "No high-similarity pairs found."
        )

    print()
    print("-" * 68)
    print("SIMILARITY SEVERITY COUNTS")
    print("-" * 68)

    severity_counts = Counter(
        result.severity
        for result in results
    )

    for severity in [
        "VERY_HIGH",
        "HIGH",
        "MEDIUM",
        "LOW",
    ]:

        print(
            f"{severity:<15} "
            f"{severity_counts.get(severity, 0)}"
        )

    print()
    print("-" * 68)
    print("FAMILY PAIR SUMMARY")
    print("-" * 68)

    family_summary = (
        family_similarity_summary(
            results
        )
    )

    if family_summary:

        sorted_summary = sorted(
            family_summary.items(),
            key=lambda item: item[1],
            reverse=True,
        )

        for (
            families,
            count,
        ) in sorted_summary[:20]:

            print(
                f"{families[0]:<28} "
                f"<-> "
                f"{families[1]:<28} "
                f"{count}"
            )

    else:

        print(
            "No suspicious family pairs."
        )

    print()
    print("-" * 68)
    print("OVERALL STATUS")
    print("-" * 68)

    very_high_count = (
        severity_counts.get(
            "VERY_HIGH",
            0,
        )
    )

    high_count = (
        severity_counts.get(
            "HIGH",
            0,
        )
    )

    if exact_duplicates:

        status = "REVIEW_REQUIRED"

        reason = (
            "Exact visual duplicates detected."
        )

    elif very_high_count > 0:

        status = "REVIEW_REQUIRED"

        reason = (
            "Very high visual similarity detected."
        )

    elif high_count > 0:

        status = "REVIEW_RECOMMENDED"

        reason = (
            "Some questions are visually similar "
            "and should be reviewed."
        )

    else:

        status = "EXCELLENT"

        reason = (
            "No suspicious visual similarity detected."
        )

    print(
        f"STATUS: {status}"
    )

    print(
        f"Reason: {reason}"
    )

    print("=" * 68)


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    print()
    print(
        "Loading question bank..."
    )

    questions = load_bank(
        DEFAULT_BANK_PATH
    )

    if not questions:

        print(
            "ERROR: No questions found."
        )

        return

    print(
        f"Loaded {len(questions)} questions."
    )

    print()
    print(
        "Comparing question pairs..."
    )

    results = analyze_bank(
        questions,
        threshold=REVIEW_THRESHOLD,
    )

    exact_duplicates = (
        find_exact_visual_duplicates(
            questions
        )
    )

    print_report(
        questions=questions,
        results=results,
        exact_duplicates=exact_duplicates,
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()