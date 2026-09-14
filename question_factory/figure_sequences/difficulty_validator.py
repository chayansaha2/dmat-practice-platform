"""
difficulty_validator.py

Family-aware difficulty validator for Figure Sequence questions.

IMPORTANT:
    Analysis only.
    This file DOES NOT modify the question bank.
    This file DOES NOT regenerate questions.

Purpose:
    Estimate cognitive difficulty using:
        - sequence length
        - logical attributes changed
        - movement complexity
        - direction changes
        - colour changes
        - shape changes
        - rotation changes
        - orientation changes
        - size changes
        - boundary/bounce logic
        - family-specific rule interactions

Difficulty:
    easy   : 0 - 39
    medium : 30 - 69
    hard   : 70 - 100

The ranges intentionally overlap so that boundary cases
are not treated as automatic failures.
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


EXPECTED_RANGES = {
    "easy": {
        "min_score": 0,
        "max_score": 39,
    },
    "medium": {
        "min_score": 30,
        "max_score": 69,
    },
    "hard": {
        "min_score": 70,
        "max_score": 100,
    },
}


# ============================================================================
# HELPERS
# ============================================================================

def get_attr(
    figure: Dict[str, Any],
    name: str,
    default: Any = None,
) -> Any:
    """
    Read a figure attribute safely.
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
    Extract sequence figures from supported bank formats.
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


def get_id(
    question: Dict[str, Any],
    index: int,
) -> str:
    """
    Return readable question ID.
    """

    return str(
        question.get("id")
        or question.get("question_id")
        or question.get("fingerprint")
        or f"Q{index + 1:03d}"
    )


# ============================================================================
# BASIC ATTRIBUTE HELPERS
# ============================================================================

def positions(
    sequence: Sequence[Dict[str, Any]],
) -> List[Tuple[Any, Any]]:
    """
    Extract x/y positions.
    """

    return [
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
    ]


def movement_vectors(
    sequence: Sequence[Dict[str, Any]],
) -> List[Optional[Tuple[int, int]]]:
    """
    Calculate movement vector between consecutive figures.
    """

    vectors = []

    for i in range(
        len(sequence) - 1
    ):

        x1 = get_attr(
            sequence[i],
            "x",
        )

        y1 = get_attr(
            sequence[i],
            "y",
        )

        x2 = get_attr(
            sequence[i + 1],
            "x",
        )

        y2 = get_attr(
            sequence[i + 1],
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
            vectors.append(
                None
            )
            continue

        vectors.append(
            (
                int(x2 - x1),
                int(y2 - y1),
            )
        )

    return vectors


def direction(
    vector: Optional[Tuple[int, int]],
) -> str:
    """
    Convert movement vector into a logical direction.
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


def directions(
    sequence: Sequence[Dict[str, Any]],
) -> List[str]:
    """
    Calculate movement directions.
    """

    return [
        direction(vector)
        for vector in movement_vectors(
            sequence
        )
    ]


def unique_count(
    values: Sequence[Any],
) -> int:
    """
    Number of unique values.
    """

    return len(
        {
            value
            for value in values
            if value is not None
        }
    )


# ============================================================================
# CHANGE DETECTION
# ============================================================================

def changed_between(
    first: Dict[str, Any],
    second: Dict[str, Any],
    attribute: str,
) -> bool:
    """
    Whether an attribute changed.
    """

    return (
        get_attr(
            first,
            attribute,
        )
        !=
        get_attr(
            second,
            attribute,
        )
    )


def count_changes(
    sequence: Sequence[Dict[str, Any]],
    attribute: str,
) -> int:
    """
    Count transitions where an attribute changes.
    """

    return sum(
        changed_between(
            sequence[i],
            sequence[i + 1],
            attribute,
        )
        for i in range(
            len(sequence) - 1
        )
    )


def position_changed(
    first: Dict[str, Any],
    second: Dict[str, Any],
) -> bool:
    """
    Position is treated as ONE logical attribute.

    This is important:
        x + y movement should not be counted as
        two separate changed attributes.
    """

    return (
        get_attr(
            first,
            "x",
        )
        !=
        get_attr(
            second,
            "x",
        )
        or
        get_attr(
            first,
            "y",
        )
        !=
        get_attr(
            second,
            "y",
        )
    )


# ============================================================================
# ROTATION
# ============================================================================

def rotation_delta(
    old: Any,
    new: Any,
) -> Optional[int]:
    """
    Calculate normalized rotation change.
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


def rotation_deltas(
    sequence: Sequence[Dict[str, Any]],
) -> List[Optional[int]]:
    """
    Calculate rotation changes.
    """

    return [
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
    ]


# ============================================================================
# BOUNDARY / BOUNCE
# ============================================================================

def is_boundary(
    figure: Dict[str, Any],
) -> bool:
    """
    Detect contact with the 5x5 boundary.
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


def boundary_contacts(
    sequence: Sequence[Dict[str, Any]],
) -> int:
    """
    Count boundary-contact figures.
    """

    return sum(
        is_boundary(
            figure
        )
        for figure in sequence
    )


def detect_bounces(
    sequence: Sequence[Dict[str, Any]],
) -> int:
    """
    Detect movement direction reversals occurring at a boundary.

    A bounce is treated as one logical rule event.
    """

    vectors = movement_vectors(
        sequence
    )

    count = 0

    for i in range(
        1,
        len(vectors),
    ):

        previous = vectors[
            i - 1
        ]

        current = vectors[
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

        if not (
            reverse_x
            or reverse_y
        ):
            continue

        bounce_figure = sequence[i]

        if is_boundary(
            bounce_figure
        ):
            count += 1

    return count


# ============================================================================
# DIRECTION COMPLEXITY
# ============================================================================

def direction_changes(
    sequence: Sequence[Dict[str, Any]],
) -> int:
    """
    Count changes in movement direction.

    A bounce reversal counts as one logical direction change.
    """

    dirs = [
        value
        for value in directions(
            sequence
        )
        if value != "unknown"
    ]

    if len(dirs) < 2:
        return 0

    return sum(
        dirs[i] != dirs[i - 1]
        for i in range(
            1,
            len(dirs),
        )
    )


# ============================================================================
# LOGICAL TRANSITION TYPES
# ============================================================================

def transition_types(
    sequence: Sequence[Dict[str, Any]],
) -> int:
    """
    Count distinct logical types of changes.

    Important:
        Position is ONE type.
        x and y are never counted separately.
    """

    types = set()

    for i in range(
        len(sequence) - 1
    ):

        first = sequence[i]
        second = sequence[i + 1]

        if position_changed(
            first,
            second,
        ):
            types.add(
                "movement"
            )

        if changed_between(
            first,
            second,
            "rotation",
        ):
            types.add(
                "rotation"
            )

        if changed_between(
            first,
            second,
            "colour",
        ):
            types.add(
                "colour"
            )

        if changed_between(
            first,
            second,
            "shape",
        ):
            types.add(
                "shape"
            )

        if changed_between(
            first,
            second,
            "orientation",
        ):
            types.add(
                "orientation"
            )

        if changed_between(
            first,
            second,
            "size",
        ):
            types.add(
                "size"
            )

    return len(types)


# ============================================================================
# FAMILY-AWARE BONUS
# ============================================================================

def family_bonus(
    family: str,
    metrics: Dict[str, Any],
) -> int:
    """
    Family-specific logical complexity bonus.

    These bonuses represent interactions between rules,
    not arbitrary difficulty inflation.
    """

    movement = (
        metrics["movement_changes"] > 0
    )

    colour = (
        metrics["colour_changes"] > 0
    )

    shape = (
        metrics["shape_changes"] > 0
    )

    rotation = (
        metrics["rotation_changes"] > 0
    )

    orientation = (
        metrics["orientation_changes"] > 0
    )

    size = (
        metrics["size_changes"] > 0
    )

    bounce = (
        metrics["bounce_detected"]
    )

    # ------------------------------------------------------------------------
    # Simple families
    # ------------------------------------------------------------------------

    if family in {
        "horizontal_movement",
        "vertical_movement",
        "diagonal_movement",
    }:
        return 0

    if family in {
        "rotation",
        "colour_cycle",
        "shape_cycle",
        "orientation_cycle",
    }:
        return 0

    # ------------------------------------------------------------------------
    # Two-rule combinations
    # ------------------------------------------------------------------------

    if family == "movement_rotation":
        return 4 if movement and rotation else 0

    if family == "movement_colour":
        return 4 if movement and colour else 0

    if family == "movement_shape":
        return 4 if movement and shape else 0

    if family == "rotation_colour":
        return 4 if rotation and colour else 0

    if family == "rotation_shape":
        return 4 if rotation and shape else 0

    # ------------------------------------------------------------------------
    # Boundary bounce
    #
    # Movement + colour + bounce is a meaningful Medium-level
    # interaction. We deliberately give it a stronger bonus
    # than the old validator but keep it below Hard territory.
    # ------------------------------------------------------------------------

    if family == "boundary_bounce":

        bonus = 0

        if movement:
            bonus += 4

        if colour:
            bonus += 5

        if bounce:
            bonus += 8

        if movement and colour:
            bonus += 5

        if movement and bounce:
            bonus += 4

        if colour and bounce:
            bonus += 3

        if movement and colour and bounce:
            bonus += 5

        return bonus

    # ------------------------------------------------------------------------
    # Three-rule combinations
    # ------------------------------------------------------------------------

    if family == "movement_rotation_colour":
        return (
            7
            if movement
            and rotation
            and colour
            else 0
        )

    if family == "movement_rotation_shape":
        return (
            7
            if movement
            and rotation
            and shape
            else 0
        )

    if family == "rotation_colour_shape":
        return (
            7
            if rotation
            and colour
            and shape
            else 0
        )

    # ------------------------------------------------------------------------
    # Full combination
    # ------------------------------------------------------------------------

    if family == "full_combination":

        active = sum(
            [
                movement,
                rotation,
                colour,
                shape,
                orientation,
                size,
            ]
        )

        if active >= 5:
            return 14

        if active >= 4:
            return 11

        if active >= 3:
            return 8

        return 4

    return 0


# ============================================================================
# SCORE
# ============================================================================

def calculate_score(
    sequence: Sequence[Dict[str, Any]],
    family: str,
) -> Dict[str, Any]:
    """
    Calculate logical difficulty score.
    """

    sequence_length = len(
        sequence
    )

    movement = movement_vectors(
        sequence
    )

    direction_list = directions(
        sequence
    )

    movement_changes = sum(
        (
            vector is not None
            and vector != (0, 0)
        )
        for vector in movement
    )

    direction_change_count = (
        direction_changes(
            sequence
        )
    )

    rotation_change_count = (
        count_changes(
            sequence,
            "rotation",
        )
    )

    colour_change_count = (
        count_changes(
            sequence,
            "colour",
        )
    )

    shape_change_count = (
        count_changes(
            sequence,
            "shape",
        )
    )

    orientation_change_count = (
        count_changes(
            sequence,
            "orientation",
        )
    )

    size_change_count = (
        count_changes(
            sequence,
            "size",
        )
    )

    bounce_count = detect_bounces(
        sequence
    )

    boundary_count = boundary_contacts(
        sequence
    )

    transition_type_count = (
        transition_types(
            sequence
        )
    )

    # ========================================================================
    # BASE SCORE
    # ========================================================================

    score = 0

    # Sequence length.
    #
    # Longer sequences require more observation,
    # but sequence length alone should never make
    # an otherwise simple pattern Hard.
    # ------------------------------------------------------------------------

    if sequence_length >= 5:
        score += 10

    elif sequence_length == 4:
        score += 6

    elif sequence_length == 3:
        score += 3

    # ========================================================================
    # MOVEMENT
    # ========================================================================

    if movement_changes > 0:

        score += 8

        if len(
            {
                vector
                for vector in movement
                if vector is not None
            }
        ) >= 2:

            score += 4

    # ========================================================================
    # DIRECTION CHANGES
    # ========================================================================

    if direction_change_count > 0:

        score += min(
            8,
            direction_change_count * 4,
        )

    # ========================================================================
    # ATTRIBUTE CHANGES
    # ========================================================================

    if colour_change_count > 0:
        score += min(
            8,
            colour_change_count * 2,
        )

    if shape_change_count > 0:
        score += min(
            8,
            shape_change_count * 2,
        )

    if rotation_change_count > 0:
        score += min(
            8,
            rotation_change_count * 2,
        )

    if orientation_change_count > 0:
        score += min(
            8,
            orientation_change_count * 2,
        )

    if size_change_count > 0:
        score += min(
            8,
            size_change_count * 2,
        )

    # ========================================================================
    # MULTIPLE LOGICAL ATTRIBUTES
    # ========================================================================

    active_attributes = sum(
        [
            movement_changes > 0,
            rotation_change_count > 0,
            colour_change_count > 0,
            shape_change_count > 0,
            orientation_change_count > 0,
            size_change_count > 0,
        ]
    )

    if active_attributes >= 2:
        score += 5

    if active_attributes >= 3:
        score += 5

    if active_attributes >= 4:
        score += 5

    if active_attributes >= 5:
        score += 5

    # ========================================================================
    # TRANSITION COMPLEXITY
    # ========================================================================

    if transition_type_count >= 2:
        score += 3

    if transition_type_count >= 3:
        score += 3

    if transition_type_count >= 4:
        score += 3

    # ========================================================================
    # BOUNDARY
    # ========================================================================

    if boundary_count > 0:

        score += 2

    # Bounce is one logical event.
    # It is not allowed to explode the score.
    # ------------------------------------------------------------------------

    if bounce_count > 0:

        score += min(
            8,
            bounce_count * 8,
        )

    # ========================================================================
    # FAMILY BONUS
    # ========================================================================

    metrics = {
        "movement_changes":
            movement_changes,

        "direction_changes":
            direction_change_count,

        "rotation_changes":
            rotation_change_count,

        "colour_changes":
            colour_change_count,

        "shape_changes":
            shape_change_count,

        "orientation_changes":
            orientation_change_count,

        "size_changes":
            size_change_count,

        "bounce_detected":
            bounce_count > 0,

        "boundary_contacts":
            boundary_count,
    }

    bonus = family_bonus(
        family,
        metrics,
    )

    score += bonus

    # ========================================================================
    # CAP
    # ========================================================================

    score = max(
        0,
        min(
            100,
            score,
        ),
    )

    # ========================================================================
    # CALCULATED DIFFICULTY
    # ========================================================================

    if score >= 70:

        calculated = "hard"

    elif score >= 40:

        calculated = "medium"

    else:

        calculated = "easy"

    return {
        "score": score,

        "calculated_difficulty":
            calculated,

        "sequence_length":
            sequence_length,

        "movement_vectors":
            movement,

        "movement_changes":
            movement_changes,

        "direction_changes":
            direction_change_count,

        "directions":
            direction_list,

        "rotation_changes":
            rotation_change_count,

        "colour_changes":
            colour_change_count,

        "shape_changes":
            shape_change_count,

        "orientation_changes":
            orientation_change_count,

        "size_changes":
            size_change_count,

        "boundary_contacts":
            boundary_count,

        "bounce_count":
            bounce_count,

        "bounce_detected":
            bounce_count > 0,

        "transition_types":
            transition_type_count,

        "active_attributes":
            active_attributes,

        "family_bonus":
            bonus,
    }


# ============================================================================
# ALIGNMENT
# ============================================================================

def alignment(
    declared: str,
    calculated: str,
    score: int,
) -> str:
    """
    Classify declared/calculated relationship.
    """

    declared = str(
        declared
    ).lower()

    calculated = str(
        calculated
    ).lower()

    if declared == calculated:
        return "MATCH"

    # Adjacent difficulty levels.
    adjacent = {
        (
            "easy",
            "medium",
        ),
        (
            "medium",
            "easy",
        ),
        (
            "medium",
            "hard",
        ),
        (
            "hard",
            "medium",
        ),
    }

    if (
        declared,
        calculated,
    ) in adjacent:

        return "NEAR"

    return "MISMATCH"


# ============================================================================
# QUESTION ANALYSIS
# ============================================================================

def analyze_question(
    question: Dict[str, Any],
    index: int,
) -> Dict[str, Any]:
    """
    Analyze one question.
    """

    sequence = get_sequence(
        question
    )

    family = str(
        question.get(
            "pattern_family"
        )
        or question.get(
            "family"
        )
        or "unknown"
    )

    declared = str(
        question.get(
            "difficulty"
        )
        or "unknown"
    ).lower()

    metrics = calculate_score(
        sequence,
        family,
    )

    result = {
        "id":
            get_id(
                question,
                index,
            ),

        "family":
            family,

        "declared":
            declared,

        **metrics,
    }

    result["alignment"] = alignment(
        declared,
        metrics[
            "calculated_difficulty"
        ],
        metrics[
            "score"
        ],
    )

    return result


# ============================================================================
# LOAD BANK
# ============================================================================

def load_bank(
    path: Path,
) -> List[Dict[str, Any]]:
    """
    Load JSONL question bank.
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
# PRINT QUESTION
# ============================================================================

def print_result(
    result: Dict[str, Any],
) -> None:
    """
    Print question difficulty result.
    """

    print()
    print(
        f"  [{result['id']}]"
    )

    print(
        f"    family            : "
        f"{result['family']}"
    )

    print(
        f"    declared          : "
        f"{result['declared']}"
    )

    print(
        f"    calculated        : "
        f"{result['calculated_difficulty']}"
    )

    print(
        f"    score             : "
        f"{result['score']}/100"
    )

    print(
        f"    sequence length   : "
        f"{result['sequence_length']}"
    )

    print(
        f"    active attributes : "
        f"{result['active_attributes']}"
    )

    print(
        f"    movement changes  : "
        f"{result['movement_changes']}"
    )

    print(
        f"    movement vectors  : "
        f"{len(set(
            vector
            for vector
            in result[
                'movement_vectors'
            ]
            if vector is not None
        ))}"
    )

    print(
        f"    direction changes : "
        f"{result['direction_changes']}"
    )

    print(
        f"    colour changes    : "
        f"{result['colour_changes']}"
    )

    print(
        f"    shape changes     : "
        f"{result['shape_changes']}"
    )

    print(
        f"    rotation changes  : "
        f"{result['rotation_changes']}"
    )

    print(
        f"    orientation       : "
        f"{result['orientation_changes']}"
    )

    print(
        f"    size changes      : "
        f"{result['size_changes']}"
    )

    print(
        f"    boundary contacts : "
        f"{result['boundary_contacts']}"
    )

    print(
        f"    bounce detected   : "
        f"{result['bounce_detected']}"
    )

    print(
        f"    transition types  : "
        f"{result['transition_types']}"
    )

    print(
        f"    family bonus      : "
        f"{result['family_bonus']}"
    )

    print(
        f"    alignment         : "
        f"{result['alignment']}"
    )


# ============================================================================
# FAMILY SUMMARY
# ============================================================================

def print_family_summary(
    results: Sequence[Dict[str, Any]],
) -> None:
    """
    Print difficulty distribution by family.
    """

    print()
    print("=" * 84)
    print(
        "DIFFICULTY SUMMARY BY FAMILY"
    )
    print("=" * 84)

    families = {}

    for result in results:

        families.setdefault(
            result["family"],
            [],
        ).append(
            result
        )

    for family in sorted(
        families
    ):

        items = families[
            family
        ]

        scores = [
            item["score"]
            for item in items
        ]

        calculated = Counter(
            item[
                "calculated_difficulty"
            ]
            for item in items
        )

        declared = Counter(
            item[
                "declared"
            ]
            for item in items
        )

        print()
        print(
            f"  {family}"
        )

        print(
            f"    questions       : "
            f"{len(items)}"
        )

        print(
            f"    declared       : "
            f"{dict(declared)}"
        )

        print(
            f"    calculated     : "
            f"{dict(calculated)}"
        )

        print(
            f"    score range    : "
            f"{min(scores)}-"
            f"{max(scores)}"
        )

        print(
            f"    average score  : "
            f"{sum(scores) / len(scores):.1f}"
        )


# ============================================================================
# MAIN
# ============================================================================

def main() -> int:
    """
    CLI entry point.
    """

    parser = argparse.ArgumentParser(
        description=(
            "Family-aware Figure Sequence "
            "difficulty validator."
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
        "--family",
        type=str,
        default=None,
        help=(
            "Analyze only one family."
        ),
    )

    parser.add_argument(
        "--show-matches",
        action="store_true",
        help=(
            "Show questions whose declared "
            "and calculated difficulty match."
        ),
    )

    args = parser.parse_args()

    print(
        "=" * 84
    )

    print(
        "ALL QUESTION DIFFICULTY ANALYSIS"
    )

    print(
        "=" * 84
    )

    print()

    # ========================================================================
    # LOAD
    # ========================================================================

    try:

        questions = load_bank(
            args.bank
        )

    except FileNotFoundError as exc:

        print(
            f"[ERROR] {exc}"
        )

        return 1

    # ========================================================================
    # ANALYZE
    # ========================================================================

    results = []

    for index, question in enumerate(
        questions
    ):

        if args.family:

            family = (
                question.get(
                    "pattern_family"
                )
                or question.get(
                    "family"
                )
            )

            if family != args.family:
                continue

        result = analyze_question(
            question,
            index,
        )

        results.append(
            result
        )

    if not results:

        print(
            "[ERROR] No questions found."
        )

        return 1

    # ========================================================================
    # PRINT RESULTS
    # ========================================================================

    for result in results:

        if (
            args.show_matches
            or result[
                "alignment"
            ]
            != "MATCH"
        ):

            print_result(
                result
            )

    # ========================================================================
    # SUMMARY
    # ========================================================================

    print_family_summary(
        results
    )

    # ========================================================================
    # MISMATCH ANALYSIS
    # ========================================================================

    mismatches = [
        result
        for result in results
        if result[
            "alignment"
        ]
        == "MISMATCH"
    ]

    near = [
        result
        for result in results
        if result[
            "alignment"
        ]
        == "NEAR"
    ]

    matches = [
        result
        for result in results
        if result[
            "alignment"
        ]
        == "MATCH"
    ]

    print()
    print("=" * 84)
    print(
        "VALIDATION RESULT"
    )
    print("=" * 84)

    print()
    print(
        f"Total questions : "
        f"{len(results)}"
    )

    print(
        f"Exact matches   : "
        f"{len(matches)}"
    )

    print(
        f"Near matches    : "
        f"{len(near)}"
    )

    print(
        f"Hard mismatches : "
        f"{len(mismatches)}"
    )

    # ========================================================================
    # HARD MISMATCH DETAILS
    # ========================================================================

    if mismatches:

        print()
        print(
            "Hard mismatches:"
        )

        for result in mismatches:

            print(
                f"  {result['id']} | "
                f"{result['family']} | "
                f"declared={result['declared']} | "
                f"calculated="
                f"{result['calculated_difficulty']} | "
                f"score={result['score']}"
            )

    # ========================================================================
    # FINAL STATUS
    # ========================================================================

    print()

    if mismatches:

        print(
            "[REVIEW] Hard difficulty "
            "mismatches detected."
        )

    else:

        print(
            "[PASS] No hard Easy-vs-Hard "
            "difficulty mismatches detected."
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