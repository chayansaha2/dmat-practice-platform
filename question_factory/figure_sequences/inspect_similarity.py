"""
Inspect a suspicious visual-similarity pair.

This tool is ANALYSIS ONLY.
It does not modify the question bank.

Default inspection:
    Q061 <-> Q065

Usage:
    python question_factory/figure_sequences/inspect_similarity.py

Or inspect another pair:
    python question_factory/figure_sequences/inspect_similarity.py 10 25
"""

from __future__ import annotations

from pathlib import Path
import json
import sys


# ============================================================
# PATH
# ============================================================

CURRENT_DIR = Path(__file__).resolve().parent

BANK_PATH = (
    CURRENT_DIR
    / "data"
    / "figure_sequence_bank.jsonl"
)


# ============================================================
# HELPERS
# ============================================================

def load_bank() -> list[dict]:
    """Load the current JSONL question bank."""

    if not BANK_PATH.exists():
        raise FileNotFoundError(
            f"Bank not found:\n{BANK_PATH}"
        )

    questions = []

    with BANK_PATH.open(
        "r",
        encoding="utf-8",
    ) as file:

        for line in file:

            line = line.strip()

            if not line:
                continue

            questions.append(
                json.loads(line)
            )

    return questions


def normalize_figure(figure) -> dict:
    """Normalize a serialized Figure dictionary."""

    if not isinstance(figure, dict):
        return {
            "shape": None,
            "colour": None,
            "rotation": None,
            "size": None,
            "orientation": None,
            "x": None,
            "y": None,
        }

    return {
        "shape": figure.get("shape"),
        "colour": figure.get("colour"),
        "rotation": figure.get("rotation"),
        "size": figure.get("size"),
        "orientation": figure.get("orientation"),
        "x": figure.get("x"),
        "y": figure.get("y"),
    }


def figure_text(figure) -> str:
    """Create a compact human-readable figure description."""

    f = normalize_figure(figure)

    return (
        f"shape={f['shape']}, "
        f"colour={f['colour']}, "
        f"rotation={f['rotation']}, "
        f"size={f['size']}, "
        f"orientation={f['orientation']}, "
        f"position=({f['x']}, {f['y']})"
    )


def compare_attribute(
    name: str,
    value_a,
    value_b,
) -> float:
    """Return 1.0 if equal, otherwise 0.0."""

    return (
        1.0
        if value_a == value_b
        else 0.0
    )


def figure_similarity_details(
    figure_a,
    figure_b,
) -> dict:
    """
    Show exactly which attributes are responsible
    for figure similarity.
    """

    a = normalize_figure(figure_a)
    b = normalize_figure(figure_b)

    details = {}

    details["shape"] = compare_attribute(
        "shape",
        a["shape"],
        b["shape"],
    )

    details["colour"] = compare_attribute(
        "colour",
        a["colour"],
        b["colour"],
    )

    details["rotation"] = compare_attribute(
        "rotation",
        a["rotation"],
        b["rotation"],
    )

    details["size"] = compare_attribute(
        "size",
        a["size"],
        b["size"],
    )

    details["orientation"] = compare_attribute(
        "orientation",
        a["orientation"],
        b["orientation"],
    )

    details["position"] = (
        1.0
        if (
            a["x"] == b["x"]
            and a["y"] == b["y"]
        )
        else 0.0
    )

    return details


def figure_similarity_score(
    figure_a,
    figure_b,
) -> float:
    """
    Calculate a simple attribute similarity score.

    This mirrors the important attributes used by the
    visual similarity validator.
    """

    weights = {
        "shape": 1.00,
        "colour": 0.90,
        "rotation": 0.75,
        "size": 0.65,
        "orientation": 0.90,
        "position": 0.85,
    }

    details = figure_similarity_details(
        figure_a,
        figure_b,
    )

    total_weight = sum(
        weights.values()
    )

    weighted = sum(
        details[name]
        * weights[name]
        for name in weights
    )

    return weighted / total_weight


# ============================================================
# TRANSITION
# ============================================================

def get_transition(
    figure_a,
    figure_b,
) -> dict:
    """Extract the rule transition between two figures."""

    a = normalize_figure(figure_a)
    b = normalize_figure(figure_b)

    if (
        a["x"] is not None
        and a["y"] is not None
        and b["x"] is not None
        and b["y"] is not None
    ):

        dx = b["x"] - a["x"]
        dy = b["y"] - a["y"]

    else:

        dx = None
        dy = None

    if (
        a["rotation"] is not None
        and b["rotation"] is not None
    ):

        rotation_change = (
            b["rotation"]
            - a["rotation"]
        ) % 360

    else:

        rotation_change = None

    return {
        "dx": dx,
        "dy": dy,
        "rotation_change": rotation_change,
        "colour_changed": (
            a["colour"]
            != b["colour"]
        ),
        "shape_changed": (
            a["shape"]
            != b["shape"]
        ),
        "orientation_changed": (
            a["orientation"]
            != b["orientation"]
        ),
        "size_changed": (
            a["size"]
            != b["size"]
        ),
    }


def print_transition(
    label: str,
    figure_a,
    figure_b,
) -> None:

    transition = get_transition(
        figure_a,
        figure_b,
    )

    print(
        f"{label}:"
    )

    print(
        f"    movement: "
        f"dx={transition['dx']}, "
        f"dy={transition['dy']}"
    )

    print(
        f"    rotation change: "
        f"{transition['rotation_change']}"
    )

    print(
        f"    colour changed: "
        f"{transition['colour_changed']}"
    )

    print(
        f"    shape changed: "
        f"{transition['shape_changed']}"
    )

    print(
        f"    orientation changed: "
        f"{transition['orientation_changed']}"
    )

    print(
        f"    size changed: "
        f"{transition['size_changed']}"
    )


# ============================================================
# SEQUENCE COMPARISON
# ============================================================

def inspect_sequences(
    sequence_a: list,
    sequence_b: list,
) -> None:

    print()
    print(
        "-" * 68
    )

    print(
        "SEQUENCE COMPARISON"
    )

    print(
        "-" * 68
    )

    length_a = len(sequence_a)
    length_b = len(sequence_b)

    print(
        f"Q-A sequence length: {length_a}"
    )

    print(
        f"Q-B sequence length: {length_b}"
    )

    common_length = min(
        length_a,
        length_b,
    )

    print()

    figure_scores = []

    for index in range(
        common_length
    ):

        figure_a = sequence_a[index]
        figure_b = sequence_b[index]

        score = figure_similarity_score(
            figure_a,
            figure_b,
        )

        figure_scores.append(
            score
        )

        print(
            f"STEP {index + 1}"
        )

        print(
            f"  Q-A: "
            f"{figure_text(figure_a)}"
        )

        print(
            f"  Q-B: "
            f"{figure_text(figure_b)}"
        )

        print(
            f"  Similarity: "
            f"{score:.4f}"
        )

        details = figure_similarity_details(
            figure_a,
            figure_b,
        )

        same_attributes = [
            name
            for name, value in details.items()
            if value == 1.0
        ]

        different_attributes = [
            name
            for name, value in details.items()
            if value == 0.0
        ]

        print(
            "  Same: "
            + (
                ", ".join(
                    same_attributes
                )
                if same_attributes
                else "none"
            )
        )

        print(
            "  Different: "
            + (
                ", ".join(
                    different_attributes
                )
                if different_attributes
                else "none"
            )
        )

        print()

    if figure_scores:

        average = (
            sum(figure_scores)
            / len(figure_scores)
        )

        print(
            f"Average figure similarity: "
            f"{average:.4f}"
        )


# ============================================================
# QUESTION INSPECTION
# ============================================================

def inspect_question_pair(
    question_a: dict,
    question_b: dict,
    index_a: int,
    index_b: int,
) -> None:

    print()
    print("=" * 68)
    print("dMAT SIMILARITY PAIR INSPECTOR")
    print("=" * 68)

    print()
    print(
        f"QUESTION A: Q{index_a:03d}"
    )

    print(
        f"Family: "
        f"{question_a.get('pattern_family')}"
    )

    print(
        f"Difficulty: "
        f"{question_a.get('difficulty')}"
    )

    print(
        f"Fingerprint: "
        f"{question_a.get('exact_fingerprint')}"
    )

    print()
    print(
        f"QUESTION B: Q{index_b:03d}"
    )

    print(
        f"Family: "
        f"{question_b.get('pattern_family')}"
    )

    print(
        f"Difficulty: "
        f"{question_b.get('difficulty')}"
    )

    print(
        f"Fingerprint: "
        f"{question_b.get('exact_fingerprint')}"
    )

    sequence_a = (
        question_a.get(
            "sequence_figures",
            [],
        )
    )

    sequence_b = (
        question_b.get(
            "sequence_figures",
            [],
        )
    )

    answer_a = question_a.get(
        "answer_figure"
    )

    answer_b = question_b.get(
        "answer_figure"
    )

    inspect_sequences(
        sequence_a,
        sequence_b,
    )

    print()
    print(
        "-" * 68
    )

    print(
        "ANSWER FIGURE COMPARISON"
    )

    print(
        "-" * 68
    )

    if (
        answer_a is not None
        and answer_b is not None
    ):

        print(
            f"Q-A answer: "
            f"{figure_text(answer_a)}"
        )

        print(
            f"Q-B answer: "
            f"{figure_text(answer_b)}"
        )

        answer_score = (
            figure_similarity_score(
                answer_a,
                answer_b,
            )
        )

        print(
            f"Answer similarity: "
            f"{answer_score:.4f}"
        )

    else:

        print(
            "One or both answer figures "
            "are unavailable."
        )

    print()
    print(
        "-" * 68
    )

    print(
        "TRANSITION COMPARISON"
    )

    print(
        "-" * 68
    )

    if len(sequence_a) >= 2:

        print_transition(
            "Q-A first transition",
            sequence_a[0],
            sequence_a[1],
        )

    if len(sequence_b) >= 2:

        print_transition(
            "Q-B first transition",
            sequence_b[0],
            sequence_b[1],
        )

    print()
    print(
        "=" * 68
    )

    print(
        "INSPECTION COMPLETE"
    )

    print(
        "=" * 68
    )


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    questions = load_bank()

    if not questions:

        print(
            "ERROR: Question bank is empty."
        )

        return

    # --------------------------------------------------------
    # Default suspicious pair
    # --------------------------------------------------------

    index_a = 61
    index_b = 65

    # --------------------------------------------------------
    # Optional command-line pair
    # --------------------------------------------------------

    if len(sys.argv) >= 3:

        try:

            index_a = int(
                sys.argv[1]
            )

            index_b = int(
                sys.argv[2]
            )

        except ValueError:

            print(
                "Usage:"
            )

            print(
                "python "
                "question_factory/figure_sequences/"
                "inspect_similarity.py "
                "61 65"
            )

            return

    # --------------------------------------------------------
    # Validate indexes
    # --------------------------------------------------------

    if not (
        1 <= index_a <= len(questions)
    ):

        print(
            f"Invalid question index: "
            f"{index_a}"
        )

        return

    if not (
        1 <= index_b <= len(questions)
    ):

        print(
            f"Invalid question index: "
            f"{index_b}"
        )

        return

    if index_a == index_b:

        print(
            "Please choose two different questions."
        )

        return

    question_a = questions[
        index_a - 1
    ]

    question_b = questions[
        index_b - 1
    ]

    inspect_question_pair(
        question_a,
        question_b,
        index_a,
        index_b,
    )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()