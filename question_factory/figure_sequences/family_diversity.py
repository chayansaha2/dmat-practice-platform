"""
family_diversity.py

Figure Sequence Family Diversity Analyzer
==========================================

Analysis-only quality-control tool.

This script DOES NOT modify the question bank.

It checks diversity INSIDE each pattern family.

It analyzes:
    - movement vectors
    - movement paths
    - starting visual states
    - shape sequences
    - colour sequences
    - rotation sequences
    - orientation sequences
    - size sequences
    - position sequences
    - transition types
    - actual transitions
    - complete visual sequences
    - stored rule signatures

Important:
-----------
A repeated transition TYPE does NOT automatically mean that questions
are too similar.

For example, these are both valid:

    red -> blue -> green
    orange -> purple -> black

Both have:

    colour_changed = True

Therefore this analyzer primarily evaluates ACTUAL VALUES and
family-specific rule combinations.

Usage:
-------

From project root:

    python question_factory/figure_sequences/family_diversity.py

Show duplicate groups:

    python question_factory/figure_sequences/family_diversity.py \
        --show-duplicates

Analyze one family:

    python question_factory/figure_sequences/family_diversity.py \
        --family movement_shape

Verbose:

    python question_factory/figure_sequences/family_diversity.py \
        --family movement_shape \
        --show-duplicates \
        --verbose
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


# ============================================================================
# CONFIGURATION
# ============================================================================

DEFAULT_BANK = (
    Path(__file__).resolve().parent
    / "data"
    / "figure_sequence_bank.jsonl"
)


# ============================================================================
# GENERIC HELPERS
# ============================================================================

def normalize_value(value: Any) -> Any:
    """
    Convert nested structures into stable hashable structures.
    """

    if isinstance(value, dict):
        return tuple(
            sorted(
                (
                    str(key),
                    normalize_value(item),
                )
                for key, item in value.items()
            )
        )

    if isinstance(value, list):
        return tuple(
            normalize_value(item)
            for item in value
        )

    if isinstance(value, tuple):
        return tuple(
            normalize_value(item)
            for item in value
        )

    return value


def percentage(value: float) -> str:
    return f"{value * 100:5.1f}%"


def question_id(
    question: Dict[str, Any],
    fallback: str,
) -> str:
    """
    Get a readable question identifier.
    """

    return str(
        question.get("id")
        or question.get("question_id")
        or question.get("fingerprint")
        or fallback
    )


# ============================================================================
# FIGURE ACCESS
# ============================================================================

def figure_attribute(
    figure: Dict[str, Any],
    attribute: str,
    default: Any = None,
) -> Any:
    """
    Read a figure attribute.

    Supports both flat and nested figure representations.
    """

    if not isinstance(figure, dict):
        return default

    if attribute in figure:
        return figure[attribute]

    data = figure.get("data")

    if isinstance(data, dict):
        return data.get(
            attribute,
            default,
        )

    return default


def get_sequence(
    question: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Extract sequence figures from the current bank schema.

    Supported locations:

        sequence_figures
        sequence
        question_data.sequence_figures
        question_data.sequence
    """

    candidates = [
        question.get("sequence_figures"),
        question.get("sequence"),
    ]

    question_data = question.get(
        "question_data"
    )

    if isinstance(question_data, dict):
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

        if not isinstance(candidate, list):
            continue

        figures = [
            item
            for item in candidate
            if isinstance(item, dict)
        ]

        if figures:
            return figures

    return []


def get_answer_figure(
    question: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """
    Extract answer figure.
    """

    candidates = [
        question.get("answer_figure"),
    ]

    question_data = question.get(
        "question_data"
    )

    if isinstance(question_data, dict):
        candidates.append(
            question_data.get(
                "answer_figure"
            )
        )

    for candidate in candidates:

        if isinstance(candidate, dict):
            return candidate

    return None


# ============================================================================
# FIGURE SIGNATURES
# ============================================================================

def figure_visual_signature(
    figure: Dict[str, Any],
) -> Tuple[Any, ...]:
    """
    Complete visible signature.

    Includes:

        shape
        colour
        rotation
        size
        orientation
        x
        y
    """

    attributes = (
        "shape",
        "colour",
        "rotation",
        "size",
        "orientation",
        "x",
        "y",
    )

    return tuple(
        normalize_value(
            figure_attribute(
                figure,
                attribute,
            )
        )
        for attribute in attributes
    )


def figure_core_signature(
    figure: Dict[str, Any],
) -> Tuple[Any, ...]:
    """
    Visible figure signature excluding position.
    """

    attributes = (
        "shape",
        "colour",
        "rotation",
        "size",
        "orientation",
    )

    return tuple(
        normalize_value(
            figure_attribute(
                figure,
                attribute,
            )
        )
        for attribute in attributes
    )


# ============================================================================
# ATTRIBUTE SEQUENCES
# ============================================================================

def attribute_sequence(
    sequence: Sequence[Dict[str, Any]],
    attribute: str,
) -> Tuple[Any, ...]:
    """
    Extract an entire attribute sequence.
    """

    return tuple(
        normalize_value(
            figure_attribute(
                figure,
                attribute,
            )
        )
        for figure in sequence
    )


def position_sequence(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[Any, ...]:
    """
    Extract complete x/y position sequence.
    """

    return tuple(
        (
            normalize_value(
                figure_attribute(
                    figure,
                    "x",
                )
            ),
            normalize_value(
                figure_attribute(
                    figure,
                    "y",
                )
            ),
        )
        for figure in sequence
    )


# ============================================================================
# MOVEMENT
# ============================================================================

def movement_vector(
    first: Dict[str, Any],
    second: Dict[str, Any],
) -> Optional[Tuple[Any, Any]]:
    """
    Calculate:

        dx = x2 - x1
        dy = y2 - y1
    """

    x1 = figure_attribute(
        first,
        "x",
    )

    y1 = figure_attribute(
        first,
        "y",
    )

    x2 = figure_attribute(
        second,
        "x",
    )

    y2 = figure_attribute(
        second,
        "y",
    )

    if not all(
        isinstance(value, (int, float))
        for value in (
            x1,
            y1,
            x2,
            y2,
        )
    ):
        return None

    return (
        x2 - x1,
        y2 - y1,
    )


def movement_path(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[Any, ...]:
    """
    Complete movement path.
    """

    if len(sequence) < 2:
        return ()

    return tuple(
        movement_vector(
            sequence[index],
            sequence[index + 1],
        )
        for index in range(
            len(sequence) - 1
        )
    )


# ============================================================================
# ROTATION
# ============================================================================

def rotation_delta(
    old_rotation: Any,
    new_rotation: Any,
) -> Any:
    """
    Normalize rotation delta.
    """

    if not isinstance(
        old_rotation,
        (int, float),
    ):
        return None

    if not isinstance(
        new_rotation,
        (int, float),
    ):
        return None

    delta = (
        new_rotation - old_rotation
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

    return delta


# ============================================================================
# TRANSITIONS
# ============================================================================

def transition_type(
    first: Dict[str, Any],
    second: Dict[str, Any],
) -> Tuple[Any, ...]:
    """
    Describe HOW a figure changes.

    This intentionally records change TYPE rather than exact values.
    """

    return (
        movement_vector(
            first,
            second,
        ),

        rotation_delta(
            figure_attribute(
                first,
                "rotation",
            ),
            figure_attribute(
                second,
                "rotation",
            ),
        ),

        (
            figure_attribute(
                first,
                "shape",
            )
            !=
            figure_attribute(
                second,
                "shape",
            )
        ),

        (
            figure_attribute(
                first,
                "colour",
            )
            !=
            figure_attribute(
                second,
                "colour",
            )
        ),

        (
            figure_attribute(
                first,
                "orientation",
            )
            !=
            figure_attribute(
                second,
                "orientation",
            )
        ),

        (
            figure_attribute(
                first,
                "size",
            )
            !=
            figure_attribute(
                second,
                "size",
            )
        ),
    )


def full_transition_types(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[Any, ...]:
    """
    Complete transition TYPE signature.
    """

    if len(sequence) < 2:
        return ()

    return tuple(
        transition_type(
            sequence[index],
            sequence[index + 1],
        )
        for index in range(
            len(sequence) - 1
        )
    )


def actual_transition(
    first: Dict[str, Any],
    second: Dict[str, Any],
) -> Tuple[Any, ...]:
    """
    Actual transition values.

    This distinguishes:

        red -> blue

    from:

        green -> orange
    """

    return (
        normalize_value(
            figure_attribute(
                first,
                "shape",
            )
        ),

        normalize_value(
            figure_attribute(
                second,
                "shape",
            )
        ),

        normalize_value(
            figure_attribute(
                first,
                "colour",
            )
        ),

        normalize_value(
            figure_attribute(
                second,
                "colour",
            )
        ),

        normalize_value(
            figure_attribute(
                first,
                "rotation",
            )
        ),

        normalize_value(
            figure_attribute(
                second,
                "rotation",
            )
        ),

        normalize_value(
            figure_attribute(
                first,
                "orientation",
            )
        ),

        normalize_value(
            figure_attribute(
                second,
                "orientation",
            )
        ),

        normalize_value(
            figure_attribute(
                first,
                "size",
            )
        ),

        normalize_value(
            figure_attribute(
                second,
                "size",
            )
        ),

        movement_vector(
            first,
            second,
        ),
    )


def full_actual_transitions(
    sequence: Sequence[Dict[str, Any]],
) -> Tuple[Any, ...]:
    """
    Complete actual transition signature.
    """

    if len(sequence) < 2:
        return ()

    return tuple(
        actual_transition(
            sequence[index],
            sequence[index + 1],
        )
        for index in range(
            len(sequence) - 1
        )
    )


# ============================================================================
# COMPLETE VISUAL SIGNATURE
# ============================================================================

def complete_visual_signature(
    sequence: Sequence[Dict[str, Any]],
    answer: Optional[Dict[str, Any]],
) -> Tuple[Any, ...]:
    """
    Complete visible question signature:

        sequence + answer
    """

    sequence_signature = tuple(
        figure_visual_signature(
            figure
        )
        for figure in sequence
    )

    if isinstance(answer, dict):
        answer_signature = (
            figure_visual_signature(
                answer
            )
        )
    else:
        answer_signature = None

    return (
        sequence_signature
        + (
            (
                "ANSWER",
                answer_signature,
            ),
        )
    )


# ============================================================================
# RULE SIGNATURE
# ============================================================================

def extract_rule_signature(
    question: Dict[str, Any],
) -> Optional[str]:
    """
    Read stored rule signature if available.
    """

    candidates = [
        question.get(
            "rule_signature"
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
                    "rule_signature"
                ),
                question_data.get(
                    "pattern_signature"
                ),
            ]
        )

    solution_data = question.get(
        "solution_data"
    )

    if isinstance(
        solution_data,
        dict,
    ):
        candidates.extend(
            [
                solution_data.get(
                    "rule_signature"
                ),
                solution_data.get(
                    "pattern_signature"
                ),
            ]
        )

    for value in candidates:

        if value is None:
            continue

        return json.dumps(
            normalize_value(value),
            sort_keys=True,
            default=str,
        )

    return None


# ============================================================================
# QUESTION ANALYSIS
# ============================================================================

def analyze_question(
    question: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Analyze one question.
    """

    sequence = get_sequence(
        question
    )

    answer = get_answer_figure(
        question
    )

    family = question.get(
        "pattern_family",
        question.get(
            "family",
            "unknown",
        ),
    )

    difficulty = question.get(
        "difficulty",
        "unknown",
    )

    return {
        "question": question,

        "family": family,

        "difficulty": difficulty,

        "sequence": sequence,

        "answer": answer,

        "sequence_length": len(
            sequence
        ),

        # ---------------------------------------------------------
        # Visual
        # ---------------------------------------------------------

        "visual_signature":
            complete_visual_signature(
                sequence,
                answer,
            ),

        "start_visual":
            (
                figure_visual_signature(
                    sequence[0]
                )
                if sequence
                else None
            ),

        "start_core":
            (
                figure_core_signature(
                    sequence[0]
                )
                if sequence
                else None
            ),

        # ---------------------------------------------------------
        # Attributes
        # ---------------------------------------------------------

        "shape_sequence":
            attribute_sequence(
                sequence,
                "shape",
            ),

        "colour_sequence":
            attribute_sequence(
                sequence,
                "colour",
            ),

        "rotation_sequence":
            attribute_sequence(
                sequence,
                "rotation",
            ),

        "orientation_sequence":
            attribute_sequence(
                sequence,
                "orientation",
            ),

        "size_sequence":
            attribute_sequence(
                sequence,
                "size",
            ),

        "position_sequence":
            position_sequence(
                sequence
            ),

        # ---------------------------------------------------------
        # Movement
        # ---------------------------------------------------------

        "movement_vector":
            (
                movement_vector(
                    sequence[0],
                    sequence[1],
                )
                if len(sequence) >= 2
                else None
            ),

        "movement_path":
            movement_path(
                sequence
            ),

        # ---------------------------------------------------------
        # Transitions
        # ---------------------------------------------------------

        "transition_types":
            full_transition_types(
                sequence
            ),

        "actual_transitions":
            full_actual_transitions(
                sequence
            ),

        # ---------------------------------------------------------
        # Explicit rule
        # ---------------------------------------------------------

        "rule_signature":
            extract_rule_signature(
                question
            ),
    }


# ============================================================================
# BANK LOADING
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
                item = json.loads(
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
                item,
                dict,
            ):
                questions.append(
                    item
                )

    return questions


# ============================================================================
# UNIQUE COUNTS
# ============================================================================

def unique_ratio(
    values: Iterable[Any],
) -> Tuple[int, int, float]:
    """
    Return:

        unique
        total
        ratio
    """

    values = list(values)

    total = len(
        values
    )

    if total == 0:
        return (
            0,
            0,
            0.0,
        )

    unique = len(
        {
            normalize_value(value)
            for value in values
        }
    )

    return (
        unique,
        total,
        unique / total,
    )


def duplicate_groups(
    values: Sequence[Any],
) -> Dict[Any, List[int]]:
    """
    Find duplicate signature groups.
    """

    groups = defaultdict(list)

    for index, value in enumerate(
        values
    ):

        groups[
            normalize_value(value)
        ].append(
            index
        )

    return {
        signature: indexes
        for signature, indexes in groups.items()
        if len(indexes) > 1
    }


# ============================================================================
# FAMILY METRICS
# ============================================================================

def family_metrics(
    analyses: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Calculate all diversity metrics.
    """

    metrics = {
        "questions": len(
            analyses
        )
    }

    fields = {
        "movement_vector":
            "movement_vectors",

        "movement_path":
            "movement_paths",

        "start_visual":
            "start_visual",

        "start_core":
            "start_core",

        "shape_sequence":
            "shape_sequences",

        "colour_sequence":
            "colour_sequences",

        "rotation_sequence":
            "rotation_sequences",

        "orientation_sequence":
            "orientation_sequences",

        "size_sequence":
            "size_sequences",

        "position_sequence":
            "position_sequences",

        "transition_types":
            "transition_types",

        "actual_transitions":
            "actual_transitions",

        "visual_signature":
            "visual_sequences",
    }

    for field, name in fields.items():

        values = [
            analysis[field]
            for analysis in analyses
            if analysis[field] is not None
        ]

        unique, total, ratio = unique_ratio(
            values
        )

        metrics[name] = {
            "unique": unique,
            "total": total,
            "ratio": ratio,
        }

    rule_values = [
        analysis["rule_signature"]
        for analysis in analyses
        if analysis["rule_signature"] is not None
    ]

    unique, total, ratio = unique_ratio(
        rule_values
    )

    metrics["rule_signatures"] = {
        "unique": unique,
        "total": total,
        "ratio": ratio,
    }

    return metrics


# ============================================================================
# FAMILY-SPECIFIC DIVERSITY SIGNATURE
# ============================================================================

def family_diversity_signature(
    family: str,
    analysis: Dict[str, Any],
) -> Tuple[Any, ...]:
    """
    Build the ACTUAL diversity signature used to judge one family.

    This is the important part of the analyzer.

    We do NOT simply ask:

        "Did something change?"

    We ask:

        "What actual rule/value combination is this question using?"
    """

    start_core = analysis[
        "start_core"
    ]

    movement_path = analysis[
        "movement_path"
    ]

    shape_sequence = analysis[
        "shape_sequence"
    ]

    colour_sequence = analysis[
        "colour_sequence"
    ]

    rotation_sequence = analysis[
        "rotation_sequence"
    ]

    orientation_sequence = analysis[
        "orientation_sequence"
    ]

    size_sequence = analysis[
        "size_sequence"
    ]

    position_sequence = analysis[
        "position_sequence"
    ]

    # =================================================================
    # MOVEMENT FAMILIES
    # =================================================================

    if family in {
        "horizontal_movement",
        "vertical_movement",
        "diagonal_movement",
    }:

        return (
            movement_path,
            start_core,
            shape_sequence,
            colour_sequence,
            rotation_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # ROTATION
    # =================================================================

    if family == "rotation":

        return (
            rotation_sequence,
            start_core,
            shape_sequence,
            colour_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # COLOUR CYCLE
    # =================================================================

    if family == "colour_cycle":

        return (
            colour_sequence,
            start_core,
            shape_sequence,
            rotation_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # SHAPE CYCLE
    # =================================================================

    if family == "shape_cycle":

        return (
            shape_sequence,
            start_core,
            colour_sequence,
            rotation_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # ORIENTATION CYCLE
    # =================================================================

    if family == "orientation_cycle":

        return (
            orientation_sequence,
            start_core,
            shape_sequence,
            colour_sequence,
            rotation_sequence,
            size_sequence,
        )

    # =================================================================
    # MOVEMENT + ROTATION
    # =================================================================

    if family == "movement_rotation":

        return (
            movement_path,
            rotation_sequence,
            start_core,
            shape_sequence,
            colour_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # MOVEMENT + COLOUR
    # =================================================================

    if family == "movement_colour":

        return (
            movement_path,
            colour_sequence,
            start_core,
            shape_sequence,
            rotation_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # ROTATION + COLOUR
    # =================================================================

    if family == "rotation_colour":

        return (
            rotation_sequence,
            colour_sequence,
            start_core,
            shape_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # MOVEMENT + SHAPE
    # =================================================================

    if family == "movement_shape":

        return (
            movement_path,
            shape_sequence,
            start_core,
            colour_sequence,
            rotation_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # ROTATION + SHAPE
    # =================================================================

    if family == "rotation_shape":

        return (
            rotation_sequence,
            shape_sequence,
            start_core,
            colour_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # BOUNDARY BOUNCE
    # =================================================================

    if family == "boundary_bounce":

        return (
            movement_path,
            position_sequence,
            start_core,
            shape_sequence,
            colour_sequence,
            rotation_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # HARD: MOVEMENT + ROTATION + COLOUR
    # =================================================================

    if family == "movement_rotation_colour":

        return (
            movement_path,
            rotation_sequence,
            colour_sequence,
            start_core,
            shape_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # HARD: MOVEMENT + ROTATION + SHAPE
    # =================================================================

    if family == "movement_rotation_shape":

        return (
            movement_path,
            rotation_sequence,
            shape_sequence,
            start_core,
            colour_sequence,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # HARD: ROTATION + COLOUR + SHAPE
    # =================================================================

    if family == "rotation_colour_shape":

        return (
            rotation_sequence,
            colour_sequence,
            shape_sequence,
            start_core,
            orientation_sequence,
            size_sequence,
        )

    # =================================================================
    # HARD: FULL COMBINATION
    # =================================================================

    if family == "full_combination":

        return (
            movement_path,
            rotation_sequence,
            colour_sequence,
            shape_sequence,
            orientation_sequence,
            size_sequence,
            start_core,
        )

    # =================================================================
    # UNKNOWN FAMILY
    # =================================================================

    return (
        analysis[
            "actual_transitions"
        ],
        analysis[
            "visual_signature"
        ],
    )


# ============================================================================
# FAMILY EXPECTATIONS
# ============================================================================

def expected_dimensions(
    family: str,
) -> List[str]:
    """
    Informational list of important dimensions.
    """

    mapping = {

        "horizontal_movement": [
            "movement_path",
            "start_core",
            "shape_sequence",
            "colour_sequence",
        ],

        "vertical_movement": [
            "movement_path",
            "start_core",
            "shape_sequence",
            "colour_sequence",
        ],

        "diagonal_movement": [
            "movement_path",
            "start_core",
            "shape_sequence",
            "colour_sequence",
        ],

        "rotation": [
            "rotation_sequence",
            "start_core",
        ],

        "colour_cycle": [
            "colour_sequence",
            "start_core",
        ],

        "shape_cycle": [
            "shape_sequence",
            "start_core",
        ],

        "orientation_cycle": [
            "orientation_sequence",
            "start_core",
        ],

        "movement_rotation": [
            "movement_path",
            "rotation_sequence",
        ],

        "movement_colour": [
            "movement_path",
            "colour_sequence",
        ],

        "rotation_colour": [
            "rotation_sequence",
            "colour_sequence",
        ],

        "movement_shape": [
            "movement_path",
            "shape_sequence",
        ],

        "rotation_shape": [
            "rotation_sequence",
            "shape_sequence",
        ],

        "boundary_bounce": [
            "movement_path",
            "position_sequence",
        ],

        "movement_rotation_colour": [
            "movement_path",
            "rotation_sequence",
            "colour_sequence",
        ],

        "movement_rotation_shape": [
            "movement_path",
            "rotation_sequence",
            "shape_sequence",
        ],

        "rotation_colour_shape": [
            "rotation_sequence",
            "colour_sequence",
            "shape_sequence",
        ],

        "full_combination": [
            "movement_path",
            "rotation_sequence",
            "colour_sequence",
            "shape_sequence",
            "orientation_sequence",
        ],
    }

    return mapping.get(
        family,
        [
            "actual_transitions",
            "visual_signature",
        ],
    )


# ============================================================================
# FAMILY RISK
# ============================================================================

def family_risk(
    family: str,
    analyses: Sequence[Dict[str, Any]],
    metrics: Dict[str, Any],
) -> Tuple[str, str]:
    """
    Determine family diversity status.

    Rules:

        HIGH
            Actual complete visual duplicate exists.

        REVIEW
            Multiple questions collapse into the same actual
            family-specific diversity signature.

        LOW
            Family has acceptable diversity.

    IMPORTANT:
        Repeated transition TYPE alone is never a HIGH condition.
    """

    total = len(
        analyses
    )

    if total <= 1:

        return (
            "INSUFFICIENT",
            "Not enough questions to evaluate family diversity.",
        )

    # =================================================================
    # 1. COMPLETE VISUAL DUPLICATE
    # =================================================================

    visual_values = [
        analysis[
            "visual_signature"
        ]
        for analysis in analyses
    ]

    visual_groups = duplicate_groups(
        visual_values
    )

    if visual_groups:

        return (
            "HIGH",
            "Duplicate complete visual sequence detected.",
        )

    # =================================================================
    # 2. FAMILY-SPECIFIC ACTUAL RULE SIGNATURE
    # =================================================================

    diversity_values = [
        family_diversity_signature(
            family,
            analysis,
        )
        for analysis in analyses
    ]

    unique_count, value_count, ratio = unique_ratio(
        diversity_values
    )

    if unique_count == 1 and total > 2:

        return (
            "REVIEW",
            "All questions collapse to the same "
            "family-specific actual diversity signature.",
        )

    # =================================================================
    # 3. VERY LOW FAMILY-SPECIFIC VARIETY
    # =================================================================

    if ratio < 0.50 and total >= 5:

        return (
            "REVIEW",
            "Family-specific actual rule/value variety is relatively low.",
        )

    # =================================================================
    # 4. EXPLICIT RULE SIGNATURE
    # =================================================================

    rule_metric = metrics[
        "rule_signatures"
    ]

    if (
        rule_metric["total"] >= 5
        and rule_metric["unique"] == 1
    ):

        return (
            "REVIEW",
            "All stored rule signatures are identical.",
        )

    # =================================================================
    # 5. PASS
    # =================================================================

    return (
        "LOW",
        "Family has acceptable actual rule/value diversity.",
    )


# ============================================================================
# PRINT METRIC
# ============================================================================

def print_metric(
    label: str,
    metric: Dict[str, Any],
) -> None:

    print(
        f"    {label:<31}"
        f"{metric['unique']:>3}/"
        f"{metric['total']:<3}"
        f"  "
        f"{percentage(metric['ratio'])}"
    )


# ============================================================================
# PRINT FAMILY REPORT
# ============================================================================

def print_family_report(
    family: str,
    analyses: Sequence[Dict[str, Any]],
    show_duplicates: bool = False,
    verbose: bool = False,
) -> Dict[str, Any]:
    """
    Print one family report.
    """

    metrics = family_metrics(
        analyses
    )

    status, message = family_risk(
        family,
        analyses,
        metrics,
    )

    print()
    print("=" * 84)
    print(
        f"FAMILY: {family}"
        f"    QUESTIONS: {len(analyses)}"
    )
    print("=" * 84)

    print(
        f"  STATUS : {status}"
    )

    print(
        f"  NOTE   : {message}"
    )

    print()
    print(
        "  Diversity metrics:"
    )

    print_metric(
        "Movement vectors",
        metrics[
            "movement_vectors"
        ],
    )

    print_metric(
        "Movement paths",
        metrics[
            "movement_paths"
        ],
    )

    print_metric(
        "Start visual states",
        metrics[
            "start_visual"
        ],
    )

    print_metric(
        "Start core states",
        metrics[
            "start_core"
        ],
    )

    print_metric(
        "Shape sequences",
        metrics[
            "shape_sequences"
        ],
    )

    print_metric(
        "Colour sequences",
        metrics[
            "colour_sequences"
        ],
    )

    print_metric(
        "Rotation sequences",
        metrics[
            "rotation_sequences"
        ],
    )

    print_metric(
        "Orientation sequences",
        metrics[
            "orientation_sequences"
        ],
    )

    print_metric(
        "Size sequences",
        metrics[
            "size_sequences"
        ],
    )

    print_metric(
        "Position sequences",
        metrics[
            "position_sequences"
        ],
    )

    print_metric(
        "Transition types",
        metrics[
            "transition_types"
        ],
    )

    print_metric(
        "Actual transitions",
        metrics[
            "actual_transitions"
        ],
    )

    print_metric(
        "Complete visual",
        metrics[
            "visual_sequences"
        ],
    )

    if metrics[
        "rule_signatures"
    ]["total"] > 0:

        print_metric(
            "Stored rule signatures",
            metrics[
                "rule_signatures"
            ],
        )

    # =================================================================
    # FAMILY SIGNATURE
    # =================================================================

    family_signatures = [
        family_diversity_signature(
            family,
            analysis,
        )
        for analysis in analyses
    ]

    unique_family_signatures, total_family_signatures, ratio = (
        unique_ratio(
            family_signatures
        )
    )

    print()
    print(
        "  Family-specific actual diversity:"
    )

    print(
        f"    Unique rule/value combinations : "
        f"{unique_family_signatures}/"
        f"{total_family_signatures}"
        f"  "
        f"{percentage(ratio)}"
    )

    print(
        f"    Important dimensions           : "
        f"{', '.join(expected_dimensions(family))}"
    )

    # =================================================================
    # DUPLICATES
    # =================================================================

    if show_duplicates:

        print()
        print(
            "  Duplicate groups:"
        )

        duplicate_fields = [
            (
                "Movement paths",
                "movement_path",
            ),
            (
                "Shape sequences",
                "shape_sequence",
            ),
            (
                "Colour sequences",
                "colour_sequence",
            ),
            (
                "Rotation sequences",
                "rotation_sequence",
            ),
            (
                "Orientation sequences",
                "orientation_sequence",
            ),
            (
                "Position sequences",
                "position_sequence",
            ),
            (
                "Transition types",
                "transition_types",
            ),
            (
                "Actual transitions",
                "actual_transitions",
            ),
            (
                "Complete visual",
                "visual_signature",
            ),
        ]

        found_duplicates = False

        for label, field in duplicate_fields:

            values = [
                analysis[field]
                for analysis in analyses
            ]

            groups = duplicate_groups(
                values
            )

            if not groups:
                continue

            found_duplicates = True

            print()
            print(
                f"    {label}:"
            )

            for indexes in groups.values():

                ids = []

                for index in indexes:

                    q = analyses[
                        index
                    ][
                        "question"
                    ]

                    ids.append(
                        question_id(
                            q,
                            f"index-{index + 1}",
                        )
                    )

                print(
                    "      "
                    + " <-> ".join(ids)
                )

        if not found_duplicates:

            print(
                "    None."
            )

    # =================================================================
    # VERBOSE
    # =================================================================

    if verbose:

        print()
        print(
            "  Question-level actual signatures:"
        )

        for index, analysis in enumerate(
            analyses,
            start=1,
        ):

            q = analysis[
                "question"
            ]

            qid = question_id(
                q,
                f"index-{index}",
            )

            print()
            print(
                f"    [{qid}]"
            )

            print(
                f"      movement vector : "
                f"{analysis['movement_vector']}"
            )

            print(
                f"      movement path   : "
                f"{analysis['movement_path']}"
            )

            print(
                f"      shapes          : "
                f"{analysis['shape_sequence']}"
            )

            print(
                f"      colours         : "
                f"{analysis['colour_sequence']}"
            )

            print(
                f"      rotations       : "
                f"{analysis['rotation_sequence']}"
            )

            print(
                f"      orientations    : "
                f"{analysis['orientation_sequence']}"
            )

            print(
                f"      sizes           : "
                f"{analysis['size_sequence']}"
            )

            print(
                f"      positions       : "
                f"{analysis['position_sequence']}"
            )

            print(
                f"      transition types: "
                f"{analysis['transition_types']}"
            )

            print(
                f"      actual changes  : "
                f"{analysis['actual_transitions']}"
            )

            print(
                f"      family signature: "
                f"{family_diversity_signature(family, analysis)}"
            )

    return {
        "family": family,
        "questions": len(
            analyses
        ),
        "status": status,
        "message": message,
        "metrics": metrics,
        "unique_family_signatures":
            unique_family_signatures,
        "family_signature_ratio":
            ratio,
    }


# ============================================================================
# CROSS-FAMILY INFORMATION
# ============================================================================

def cross_family_analysis(
    analyses: Sequence[Dict[str, Any]],
) -> None:
    """
    Informational cross-family analysis.

    Reused transition TYPES are not considered errors.
    """

    groups = defaultdict(list)

    for analysis in analyses:

        signature = normalize_value(
            analysis[
                "transition_types"
            ]
        )

        q = analysis[
            "question"
        ]

        groups[
            signature
        ].append(
            (
                analysis[
                    "family"
                ],
                question_id(
                    q,
                    "unknown",
                ),
            )
        )

    repeated = {
        signature: values
        for signature, values in groups.items()
        if len(values) > 1
    }

    print()
    print("-" * 84)
    print(
        "CROSS-FAMILY TRANSITION TYPE INFORMATION"
    )
    print("-" * 84)

    print(
        f"Unique transition-type signatures : "
        f"{len(groups)}"
    )

    print(
        f"Repeated transition-type groups   : "
        f"{len(repeated)}"
    )

    print()

    if not repeated:

        print(
            "No repeated transition-type signatures."
        )

        return

    print(
        "NOTE:"
    )

    print(
        "Repeated transition types are expected "
        "and are NOT treated as duplicates."
    )

    print(
        "Actual visual/value signatures are used "
        "for diversity decisions."
    )

    shown = 0

    for values in repeated.values():

        formatted = [
            f"{family}:{qid}"
            for family, qid in values
        ]

        print(
            "  "
            + " <-> ".join(formatted)
        )

        shown += 1

        if shown >= 20:

            remaining = (
                len(repeated)
                - shown
            )

            if remaining > 0:

                print(
                    f"  ... and {remaining} more groups"
                )

            break


# ============================================================================
# OVERALL REPORT
# ============================================================================

def overall_report(
    reports: Sequence[Dict[str, Any]],
) -> None:
    """
    Print final summary.
    """

    print()
    print("#" * 84)
    print(
        "# OVERALL FAMILY DIVERSITY"
    )
    print("#" * 84)

    counts = Counter(
        report[
            "status"
        ]
        for report in reports
    )

    total_questions = sum(
        report[
            "questions"
        ]
        for report in reports
    )

    print()
    print(
        f"Families analyzed : "
        f"{len(reports)}"
    )

    print(
        f"Questions analyzed: "
        f"{total_questions}"
    )

    print(
        f"LOW               : "
        f"{counts.get('LOW', 0)}"
    )

    print(
        f"REVIEW            : "
        f"{counts.get('REVIEW', 0)}"
    )

    print(
        f"HIGH              : "
        f"{counts.get('HIGH', 0)}"
    )

    print(
        f"INSUFFICIENT      : "
        f"{counts.get('INSUFFICIENT', 0)}"
    )

    print()
    print(
        "Family status:"
    )

    for report in reports:

        print(
            f"  "
            f"{report['family']:<32}"
            f"{report['status']:<15}"
            f"{report['questions']:>4} questions"
        )

    # =================================================================
    # FINAL DECISION
    # =================================================================

    high = [
        report
        for report in reports
        if report[
            "status"
        ] == "HIGH"
    ]

    review = [
        report
        for report in reports
        if report[
            "status"
        ] == "REVIEW"
    ]

    print()

    if high:

        print(
            "[ACTION REQUIRED]"
        )

        for report in high:

            print(
                f"  - {report['family']}: "
                f"{report['message']}"
            )

    elif review:

        print(
            "[REVIEW RECOMMENDED]"
        )

        for report in review:

            print(
                f"  - {report['family']}: "
                f"{report['message']}"
            )

    else:

        print(
            "[PASS] All families have acceptable "
            "actual rule/value diversity."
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
            "Analyze diversity inside each Figure Sequence "
            "pattern family."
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
            "Analyze only one pattern family."
        ),
    )

    parser.add_argument(
        "--show-duplicates",
        action="store_true",
        help=(
            "Show duplicate signatures."
        ),
    )

    parser.add_argument(
        "--verbose",
        action="store_true",
        help=(
            "Show question-level signatures."
        ),
    )

    args = parser.parse_args()

    # =================================================================
    # HEADER
    # =================================================================

    print("=" * 84)
    print(
        "FIGURE SEQUENCE FAMILY DIVERSITY ANALYZER"
    )
    print("=" * 84)

    print()
    print(
        f"Bank: {args.bank}"
    )

    # =================================================================
    # LOAD
    # =================================================================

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

    print(
        f"Questions loaded: "
        f"{len(questions)}"
    )

    if not questions:

        print()
        print(
            "[ERROR] Bank is empty."
        )

        return 1

    # =================================================================
    # ANALYZE
    # =================================================================

    analyses = [
        analyze_question(
            question
        )
        for question in questions
    ]

    # =================================================================
    # GROUP FAMILIES
    # =================================================================

    families = defaultdict(list)

    for analysis in analyses:

        family = analysis[
            "family"
        ]

        if (
            args.family is not None
            and family != args.family
        ):
            continue

        families[
            family
        ].append(
            analysis
        )

    if not families:

        print()
        print(
            "[ERROR] No matching family found."
        )

        print()
        print(
            "Available families:"
        )

        available = sorted(
            {
                analysis[
                    "family"
                ]
                for analysis in analyses
            }
        )

        for family in available:

            print(
                f"  - {family}"
            )

        return 1

    # =================================================================
    # FAMILY REPORTS
    # =================================================================

    reports = []

    for family in sorted(
        families
    ):

        report = print_family_report(
            family=family,
            analyses=families[
                family
            ],
            show_duplicates=args.show_duplicates,
            verbose=args.verbose,
        )

        reports.append(
            report
        )

    # =================================================================
    # CROSS-FAMILY
    # =================================================================

    if args.family is None:

        selected_analyses = [
            analysis
            for family_analyses in families.values()
            for analysis in family_analyses
        ]

        cross_family_analysis(
            selected_analyses
        )

    # =================================================================
    # OVERALL
    # =================================================================

    overall_report(
        reports
    )

    # =================================================================
    # COMPLETE
    # =================================================================

    print()
    print("=" * 84)
    print(
        "ANALYSIS COMPLETE"
    )
    print("=" * 84)

    return 0


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":

    raise SystemExit(
        main()
    )