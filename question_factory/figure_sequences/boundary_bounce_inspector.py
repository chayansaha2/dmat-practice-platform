"""
boundary_bounce_inspector.py

Inspect all boundary_bounce questions in the Figure Sequence bank.

Analysis only:
    - does NOT modify the bank
    - does NOT regenerate questions
    - does NOT change difficulty

Checks:
    - starting position
    - movement vectors
    - movement directions
    - bounce location
    - bounce direction
    - colour sequence
    - shape sequence
    - rotation sequence
    - orientation sequence
    - size sequence
    - transition signatures
    - full visual signatures
    - answer figure
    - structural fingerprints
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


# ============================================================================
# CONFIG
# ============================================================================

DEFAULT_BANK = (
    Path(__file__).resolve().parent
    / "data"
    / "figure_sequence_bank.jsonl"
)


# ============================================================================
# HELPERS
# ============================================================================

def normalize(value: Any) -> Any:
    """
    Convert nested values into hashable deterministic structures.
    """

    if isinstance(value, dict):
        return tuple(
            sorted(
                (
                    str(k),
                    normalize(v),
                )
                for k, v in value.items()
            )
        )

    if isinstance(value, list):
        return tuple(
            normalize(v)
            for v in value
        )

    if isinstance(value, tuple):
        return tuple(
            normalize(v)
            for v in value
        )

    return value


def get_attr(
    figure: Dict[str, Any],
    name: str,
    default: Any = None,
) -> Any:
    """
    Read an attribute from a figure.
    """

    if not isinstance(
        figure,
        dict,
    ):
        return default

    if name in figure:
        return figure[name]

    data = figure.get(
        "data"
    )

    if isinstance(
        data,
        dict,
    ):
        return data.get(
            name,
            default,
        )

    return default


def get_sequence(
    question: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Extract sequence figures.
    """

    candidates = [
        question.get(
            "sequence_figures"
        ),
        question.get(
            "sequence"
        ),
    ]

    question_data = question.get(
        "question_data"
    )

    if isinstance(
        question_data,
        dict,
    ):
        candidates.extend(
            [
                question_data.get(
                    "sequence_figures"
                ),
                question_data.get(
                    "sequence"
                ),
            ]
        )

    for candidate in candidates:

        if isinstance(
            candidate,
            list,
        ):

            figures = [
                item
                for item in candidate
                if isinstance(
                    item,
                    dict,
                )
            ]

            if figures:
                return figures

    return []


def get_answer(
    question: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """
    Extract answer figure.
    """

    answer = question.get(
        "answer_figure"
    )

    if isinstance(
        answer,
        dict,
    ):
        return answer

    question_data = question.get(
        "question_data"
    )

    if isinstance(
        question_data,
        dict,
    ):

        answer = question_data.get(
            "answer_figure"
        )

        if isinstance(
            answer,
            dict,
        ):
            return answer

    return None


def question_identifier(
    question: Dict[str, Any],
    index: int,
) -> str:
    """
    Get readable question identifier.
    """

    return str(
        question.get("id")
        or question.get("question_id")
        or question.get("fingerprint")
        or f"Q{index + 1:03d}"
    )


# ============================================================================
# MOVEMENT
# ============================================================================

def movement_vector(
    first: Dict[str, Any],
    second: Dict[str, Any],
) -> Optional[Tuple[int, int]]:
    """
    Calculate dx/dy.
    """

    x1 = get_attr(
        first,
        "x",
    )

    y1 = get_attr(
        first,
        "y",
    )

    x2 = get_attr(
        second,
        "x",
    )

    y2 = get_attr(
        second,
        "y",
    )

    if not all(
        isinstance(
            value,
            (int, float),
        )
        for value in (
            x1,
            y1,
            x2,
            y2,
        )
    ):
        return None

    return (
        int(x2 - x1),
        int(y2 - y1),
    )


def direction(
    vector: Optional[Tuple[int, int]],
) -> str:
    """
    Convert movement vector to direction.
    """

    if vector is None:
        return "unknown"

    dx, dy = vector

    if dx == 0 and dy == 0:
        return "stationary"

    if dx > 0 and dy == 0:
        return "right"

    if dx < 0 and dy == 0:
        return "left"

    if dx == 0 and dy > 0:
        return "down"

    if dx == 0 and dy < 0:
        return "up"

    if dx > 0 and dy > 0:
        return "down_right"

    if dx > 0 and dy < 0:
        return "up_right"

    if dx < 0 and dy > 0:
        return "down_left"

    if dx < 0 and dy < 0:
        return "up_left"

    return "other"


def movement_path(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[Any, ...]:
    """
    Return all movement vectors.
    """

    if len(sequence) < 2:
        return ()

    return tuple(
        movement_vector(
            sequence[i],
            sequence[i + 1],
        )
        for i in range(
            len(sequence) - 1
        )
    )


def direction_path(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[str, ...]:
    """
    Return all movement directions.
    """

    return tuple(
        direction(vector)
        for vector in movement_path(
            sequence
        )
    )


# ============================================================================
# BOUNDARY
# ============================================================================

def is_boundary(
    figure: Dict[str, Any],
) -> bool:
    """
    Detect 5x5 boundary.
    """

    x = get_attr(
        figure,
        "x",
    )

    y = get_attr(
        figure,
        "y",
    )

    if not isinstance(
        x,
        (int, float),
    ):
        return False

    if not isinstance(
        y,
        (int, float),
    ):
        return False

    return (
        x in (0, 4)
        or y in (0, 4)
    )


def boundary_indices(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[int, ...]:
    """
    Return indexes where the figure touches the boundary.
    """

    return tuple(
        index
        for index, figure in enumerate(
            sequence
        )
        if is_boundary(
            figure
        )
    )


# ============================================================================
# BOUNCE ANALYSIS
# ============================================================================

def bounce_details(
    sequence: Sequence[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Identify direction reversal at boundary.
    """

    result = []

    path = movement_path(
        sequence
    )

    directions = tuple(
        direction(vector)
        for vector in path
    )

    for i in range(
        1,
        len(path),
    ):

        previous = path[
            i - 1
        ]

        current = path[
            i
        ]

        if (
            previous is None
            or current is None
        ):
            continue

        prev_dx, prev_dy = previous
        curr_dx, curr_dy = current

        reverse_x = (
            prev_dx != 0
            and curr_dx != 0
            and (
                (
                    prev_dx > 0
                    and curr_dx < 0
                )
                or
                (
                    prev_dx < 0
                    and curr_dx > 0
                )
            )
        )

        reverse_y = (
            prev_dy != 0
            and curr_dy != 0
            and (
                (
                    prev_dy > 0
                    and curr_dy < 0
                )
                or
                (
                    prev_dy < 0
                    and curr_dy > 0
                )
            )
        )

        if (
            reverse_x
            or reverse_y
        ):

            figure_index = i

            result.append(
                {
                    "transition": (
                        figure_index
                        - 1,
                        figure_index,
                    ),
                    "position": (
                        get_attr(
                            sequence[
                                figure_index
                            ],
                            "x",
                        ),
                        get_attr(
                            sequence[
                                figure_index
                            ],
                            "y",
                        ),
                    ),
                    "before": directions[
                        i - 1
                    ],
                    "after": directions[
                        i
                    ],
                    "at_boundary": is_boundary(
                        sequence[
                            figure_index
                        ]
                    ),
                }
            )

    return result


# ============================================================================
# ATTRIBUTE SEQUENCES
# ============================================================================

def values(
    sequence: Sequence[Dict[str, Any]],
    attribute: str,
) -> Tuple[Any, ...]:
    """
    Return attribute sequence.
    """

    return tuple(
        get_attr(
            figure,
            attribute,
        )
        for figure in sequence
    )


def positions(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[Tuple[Any, Any], ...]:
    """
    Return position sequence.
    """

    return tuple(
        (
            get_attr(
                figure,
                "x",
            ),
            get_attr(
                figure,
                "y",
            ),
        )
        for figure in sequence
    )


# ============================================================================
# ROTATION DELTAS
# ============================================================================

def rotation_delta(
    old: Any,
    new: Any,
) -> Optional[int]:
    """
    Calculate normalized rotation delta.
    """

    if not isinstance(
        old,
        (int, float),
    ):
        return None

    if not isinstance(
        new,
        (int, float),
    ):
        return None

    delta = (
        new - old
    ) % 360

    if delta == 270:
        return -90

    if delta == 180:
        return 180

    if delta == 90:
        return 90

    if delta == 0:
        return 0

    if delta > 180:
        delta -= 360

    return int(delta)


def rotation_path(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[Any, ...]:
    """
    Return rotation deltas.
    """

    if len(sequence) < 2:
        return ()

    return tuple(
        rotation_delta(
            get_attr(
                sequence[i],
                "rotation",
            ),
            get_attr(
                sequence[i + 1],
                "rotation",
            ),
        )
        for i in range(
            len(sequence) - 1
        )
    )


# ============================================================================
# TRANSITION SIGNATURE
# ============================================================================

def transition_signature(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[Any, ...]:
    """
    Full rule transition signature.

    Each transition records:

        movement
        rotation change
        colour change
        shape change
        orientation change
        size change
    """

    if len(sequence) < 2:
        return ()

    signatures = []

    for i in range(
        len(sequence) - 1
    ):

        first = sequence[i]
        second = sequence[i + 1]

        movement = movement_vector(
            first,
            second,
        )

        rotation = rotation_delta(
            get_attr(
                first,
                "rotation",
            ),
            get_attr(
                second,
                "rotation",
            ),
        )

        signatures.append(
            (
                movement,
                rotation,

                get_attr(
                    first,
                    "colour",
                )
                !=
                get_attr(
                    second,
                    "colour",
                ),

                get_attr(
                    first,
                    "shape",
                )
                !=
                get_attr(
                    second,
                    "shape",
                ),

                get_attr(
                    first,
                    "orientation",
                )
                !=
                get_attr(
                    second,
                    "orientation",
                ),

                get_attr(
                    first,
                    "size",
                )
                !=
                get_attr(
                    second,
                    "size",
                ),
            )
        )

    return tuple(
        normalize(item)
        for item in signatures
    )


# ============================================================================
# FULL VISUAL SIGNATURE
# ============================================================================

def figure_signature(
    figure: Dict[str, Any],
) -> Tuple[Any, ...]:
    """
    Full visual state.
    """

    return (
        get_attr(
            figure,
            "shape",
        ),
        get_attr(
            figure,
            "colour",
        ),
        get_attr(
            figure,
            "rotation",
        ),
        get_attr(
            figure,
            "size",
        ),
        get_attr(
            figure,
            "orientation",
        ),
        get_attr(
            figure,
            "x",
        ),
        get_attr(
            figure,
            "y",
        ),
    )


def full_sequence_signature(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[Any, ...]:
    """
    Full sequence visual signature.
    """

    return tuple(
        normalize(
            figure_signature(
                figure
            )
        )
        for figure in sequence
    )


# ============================================================================
# QUESTION INSPECTION
# ============================================================================

def inspect_question(
    question: Dict[str, Any],
    index: int,
) -> Dict[str, Any]:
    """
    Inspect one boundary-bounce question.
    """

    sequence = get_sequence(
        question
    )

    answer = get_answer(
        question
    )

    movement = movement_path(
        sequence
    )

    directions = direction_path(
        sequence
    )

    bounce = bounce_details(
        sequence
    )

    result = {
        "id": question_identifier(
            question,
            index,
        ),

        "difficulty": question.get(
            "difficulty"
        ),

        "fingerprint": question.get(
            "fingerprint"
        ),

        "structural_fingerprint":
            question.get(
                "structural_fingerprint"
            ),

        "sequence_length":
            len(sequence),

        "start_position":
            positions(sequence)[0]
            if sequence
            else None,

        "positions":
            positions(sequence),

        "movement":
            movement,

        "directions":
            directions,

        "boundary_indices":
            boundary_indices(
                sequence
            ),

        "bounce_details":
            bounce,

        "bounce_count":
            len(bounce),

        "shapes":
            values(
                sequence,
                "shape",
            ),

        "colours":
            values(
                sequence,
                "colour",
            ),

        "rotations":
            values(
                sequence,
                "rotation",
            ),

        "rotation_deltas":
            rotation_path(
                sequence
            ),

        "orientations":
            values(
                sequence,
                "orientation",
            ),

        "sizes":
            values(
                sequence,
                "size",
            ),

        "transition_signature":
            transition_signature(
                sequence
            ),

        "full_sequence_signature":
            full_sequence_signature(
                sequence
            ),

        "answer":
            figure_signature(
                answer
            )
            if answer
            else None,

        "rule_signature":
            question.get(
                "rule_signature"
            ),
    }

    return result


# ============================================================================
# LOAD BANK
# ============================================================================

def load_bank(
    path: Path,
) -> List[Dict[str, Any]]:
    """
    Load JSONL bank.
    """

    if not path.exists():

        raise FileNotFoundError(
            f"Bank not found: {path}"
        )

    questions = []

    with path.open(
        "r",
        encoding="utf-8",
    ) as handle:

        for line_number, line in enumerate(
            handle,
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
                    f"[WARNING] Invalid JSON "
                    f"at line {line_number}: "
                    f"{exc}"
                )

                continue

            if isinstance(
                question,
                dict,
            ):

                questions.append(
                    question
                )

    return questions


# ============================================================================
# DUPLICATE REPORT
# ============================================================================

def duplicate_groups(
    inspections: Sequence[Dict[str, Any]],
    key: str,
) -> List[List[Dict[str, Any]]]:
    """
    Find duplicate groups for a particular signature.
    """

    grouped = {}

    for item in inspections:

        signature = normalize(
            item[key]
        )

        grouped.setdefault(
            signature,
            [],
        ).append(
            item
        )

    return [
        group
        for group in grouped.values()
        if len(group) > 1
    ]


# ============================================================================
# PRINT QUESTION
# ============================================================================

def print_question(
    item: Dict[str, Any],
) -> None:
    """
    Print detailed inspection.
    """

    print()
    print("-" * 84)
    print(
        f"QUESTION {item['id']}"
    )
    print("-" * 84)

    print(
        f"Difficulty          : "
        f"{item['difficulty']}"
    )

    print(
        f"Fingerprint         : "
        f"{item['fingerprint']}"
    )

    print(
        f"Structural FP       : "
        f"{item['structural_fingerprint']}"
    )

    print(
        f"Sequence length     : "
        f"{item['sequence_length']}"
    )

    print(
        f"Start position      : "
        f"{item['start_position']}"
    )

    print(
        f"Positions           : "
        f"{item['positions']}"
    )

    print(
        f"Movement            : "
        f"{item['movement']}"
    )

    print(
        f"Directions          : "
        f"{item['directions']}"
    )

    print(
        f"Boundary indices    : "
        f"{item['boundary_indices']}"
    )

    print(
        f"Bounce count        : "
        f"{item['bounce_count']}"
    )

    if item["bounce_details"]:

        for bounce in item[
            "bounce_details"
        ]:

            print(
                f"  Bounce            : "
                f"{bounce}"
            )

    print(
        f"Shapes              : "
        f"{item['shapes']}"
    )

    print(
        f"Colours             : "
        f"{item['colours']}"
    )

    print(
        f"Rotations           : "
        f"{item['rotations']}"
    )

    print(
        f"Rotation deltas     : "
        f"{item['rotation_deltas']}"
    )

    print(
        f"Orientations        : "
        f"{item['orientations']}"
    )

    print(
        f"Sizes               : "
        f"{item['sizes']}"
    )

    print(
        f"Transition signature:"
    )

    for transition in item[
        "transition_signature"
    ]:

        print(
            f"  {transition}"
        )

    print(
        f"Answer              : "
        f"{item['answer']}"
    )

    print(
        f"Rule signature      : "
        f"{item['rule_signature']}"
    )


# ============================================================================
# SUMMARY
# ============================================================================

def print_summary(
    inspections: Sequence[Dict[str, Any]],
) -> None:
    """
    Print family-level summary.
    """

    print()
    print("=" * 84)
    print(
        "BOUNDARY BOUNCE FAMILY SUMMARY"
    )
    print("=" * 84)

    total = len(
        inspections
    )

    print()
    print(
        f"Questions analyzed : "
        f"{total}"
    )

    if not inspections:
        return

    # ------------------------------------------------------------------------
    # Unique metrics
    # ------------------------------------------------------------------------

    metrics = {
        "start positions":
            [
                item[
                    "start_position"
                ]
                for item in inspections
            ],

        "movement paths":
            [
                item[
                    "movement"
                ]
                for item in inspections
            ],

        "direction paths":
            [
                item[
                    "directions"
                ]
                for item in inspections
            ],

        "bounce locations":
            [
                tuple(
                    (
                        bounce[
                            "position"
                        ],
                        bounce[
                            "before"
                        ],
                        bounce[
                            "after"
                        ],
                    )
                    for bounce
                    in item[
                        "bounce_details"
                    ]
                )
                for item in inspections
            ],

        "colour sequences":
            [
                item[
                    "colours"
                ]
                for item in inspections
            ],

        "shape sequences":
            [
                item[
                    "shapes"
                ]
                for item in inspections
            ],

        "rotation sequences":
            [
                item[
                    "rotations"
                ]
                for item in inspections
            ],

        "orientation sequences":
            [
                item[
                    "orientations"
                ]
                for item in inspections
            ],

        "size sequences":
            [
                item[
                    "sizes"
                ]
                for item in inspections
            ],

        "transition signatures":
            [
                item[
                    "transition_signature"
                ]
                for item in inspections
            ],

        "full visual sequences":
            [
                item[
                    "full_sequence_signature"
                ]
                for item in inspections
            ],

        "answers":
            [
                item[
                    "answer"
                ]
                for item in inspections
            ],
    }

    print()

    for name, values_list in metrics.items():

        unique = len(
            {
                normalize(value)
                for value in values_list
            }
        )

        print(
            f"{name:<26}: "
            f"{unique}/{total} unique"
        )

    # ------------------------------------------------------------------------
    # Bounce statistics
    # ------------------------------------------------------------------------

    bounce_counts = Counter(
        item[
            "bounce_count"
        ]
        for item in inspections
    )

    print()
    print(
        "Bounce count distribution:"
    )

    for count in sorted(
        bounce_counts
    ):

        print(
            f"  {count} bounce(s): "
            f"{bounce_counts[count]}"
        )

    # ------------------------------------------------------------------------
    # Rule signatures
    # ------------------------------------------------------------------------

    rule_signatures = [
        normalize(
            item[
                "rule_signature"
            ]
        )
        for item in inspections
    ]

    available_rule_signatures = [
        signature
        for signature in rule_signatures
        if signature not in (
            None,
            "None",
        )
    ]

    print()

    if available_rule_signatures:

        print(
            "Declared rule signatures:"
        )

        counter = Counter(
            available_rule_signatures
        )

        for signature, count in counter.items():

            print(
                f"  {count}x "
                f"{signature}"
            )

    else:

        print(
            "Declared rule signatures: "
            "not stored in bank"
        )

    # ------------------------------------------------------------------------
    # Duplicate transition groups
    # ------------------------------------------------------------------------

    transition_duplicates = duplicate_groups(
        inspections,
        "transition_signature",
    )

    print()
    print(
        f"Duplicate transition groups: "
        f"{len(transition_duplicates)}"
    )

    for group in transition_duplicates:

        print(
            "  "
            + ", ".join(
                item["id"]
                for item in group
            )
        )

    # ------------------------------------------------------------------------
    # Duplicate movement groups
    # ------------------------------------------------------------------------

    movement_duplicates = duplicate_groups(
        inspections,
        "movement",
    )

    print()
    print(
        f"Duplicate movement groups: "
        f"{len(movement_duplicates)}"
    )

    for group in movement_duplicates:

        print(
            "  "
            + ", ".join(
                item["id"]
                for item in group
            )
        )

    # ------------------------------------------------------------------------
    # Final status
    # ------------------------------------------------------------------------

    full_visual_duplicates = duplicate_groups(
        inspections,
        "full_sequence_signature",
    )

    print()
    print("=" * 84)

    if full_visual_duplicates:

        print(
            "[REVIEW] Exact full-sequence "
            "duplicates detected."
        )

    elif transition_duplicates:

        print(
            "[REVIEW] Some questions share "
            "the same transition rule."
        )

    elif movement_duplicates:

        print(
            "[INFO] Some questions share "
            "the same movement path, but "
            "other attributes may differ."
        )

    else:

        print(
            "[PASS] No duplicate rule structures "
            "detected within boundary_bounce."
        )

    print("=" * 84)


# ============================================================================
# MAIN
# ============================================================================

def main() -> int:
    """
    CLI entry point.
    """

    parser = argparse.ArgumentParser(
        description=(
            "Inspect boundary_bounce "
            "Figure Sequence questions."
        )
    )

    parser.add_argument(
        "--bank",
        type=Path,
        default=DEFAULT_BANK,
        help=(
            "Path to figure_sequence_bank.jsonl"
        ),
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help=(
            "Print detailed information "
            "for every question."
        ),
    )

    args = parser.parse_args()

    print(
        "=" * 84
    )

    print(
        "BOUNDARY BOUNCE INSPECTOR"
    )

    print(
        "=" * 84
    )

    print()
    print(
        f"Bank: {args.bank}"
    )

    # ========================================================================
    # LOAD
    # ========================================================================

    try:

        questions = load_bank(
            args.bank
        )

    except FileNotFoundError as exc:

        print()
        print(
            f"[ERROR] {exc}"
        )

        return 1

    # ========================================================================
    # FILTER
    # ========================================================================

    boundary_questions = [
        (
            index,
            question,
        )
        for index, question
        in enumerate(
            questions
        )
        if question.get(
            "pattern_family"
        ) == "boundary_bounce"
        or question.get(
            "family"
        ) == "boundary_bounce"
    ]

    print()
    print(
        f"Total bank questions : "
        f"{len(questions)}"
    )

    print(
        f"Boundary questions   : "
        f"{len(boundary_questions)}"
    )

    if not boundary_questions:

        print()
        print(
            "[ERROR] No boundary_bounce "
            "questions found."
        )

        return 1

    # ========================================================================
    # INSPECT
    # ========================================================================

    inspections = [
        inspect_question(
            question,
            index,
        )
        for index, question
        in boundary_questions
    ]

    # ========================================================================
    # DETAILED OUTPUT
    # ========================================================================

    if args.verbose:

        for item in inspections:

            print_question(
                item
            )

    # ========================================================================
    # SUMMARY
    # ========================================================================

    print_summary(
        inspections
    )

    print()
    print(
        "ANALYSIS COMPLETE"
    )

    return 0


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":

    raise SystemExit(
        main()
    )