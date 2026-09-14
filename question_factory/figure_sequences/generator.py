from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple, List, Dict, Any
import random
import hashlib
import math


# ============================================================
# CONFIGURATION
# ============================================================

GRID_SIZE = 5

SHAPES = (
    "circle",
    "square",
    "triangle",
    "diamond",
    "hexagon",
)

COLOURS = (
    "black",
    "blue",
    "green",
    "red",
    "orange",
    "purple",
)

ORIENTATIONS = (
    "horizontal",
    "diagonal_down",
    "vertical",
    "diagonal_up",
    "horizontal_reverse",
    "diagonal_up_reverse",
    "vertical_reverse",
    "diagonal_down_reverse",
)

ROTATIONS = (
    0,
    90,
    180,
    270,
)


# ============================================================
# FIGURE
# ============================================================

@dataclass(frozen=True)
class Figure:
    shape: str
    x: int
    y: int
    rotation: int = 0
    size: int = 1
    colour: str = "black"
    orientation: str = "horizontal"

    def signature(self) -> Tuple:
        return (
            self.shape,
            self.x,
            self.y,
            self.rotation,
            self.size,
            self.colour,
            self.orientation,
        )


# ============================================================
# BASIC TRANSFORMATIONS
# ============================================================

def move(
    figure: Figure,
    dx: int,
    dy: int,
) -> Figure:

    return Figure(
        shape=figure.shape,
        x=figure.x + dx,
        y=figure.y + dy,
        rotation=figure.rotation,
        size=figure.size,
        colour=figure.colour,
        orientation=figure.orientation,
    )


def rotate(
    figure: Figure,
    degrees: int,
) -> Figure:

    return Figure(
        shape=figure.shape,
        x=figure.x,
        y=figure.y,
        rotation=(figure.rotation + degrees) % 360,
        size=figure.size,
        colour=figure.colour,
        orientation=figure.orientation,
    )


def change_colour(
    figure: Figure,
    colour: str,
) -> Figure:

    return Figure(
        shape=figure.shape,
        x=figure.x,
        y=figure.y,
        rotation=figure.rotation,
        size=figure.size,
        colour=colour,
        orientation=figure.orientation,
    )


def change_size(
    figure: Figure,
    size: int,
) -> Figure:

    return Figure(
        shape=figure.shape,
        x=figure.x,
        y=figure.y,
        rotation=figure.rotation,
        size=size,
        colour=figure.colour,
        orientation=figure.orientation,
    )


def change_orientation(
    figure: Figure,
    orientation: str,
) -> Figure:

    return Figure(
        shape=figure.shape,
        x=figure.x,
        y=figure.y,
        rotation=figure.rotation,
        size=figure.size,
        colour=figure.colour,
        orientation=orientation,
    )


def change_shape(
    figure: Figure,
    shape: str,
) -> Figure:

    return Figure(
        shape=shape,
        x=figure.x,
        y=figure.y,
        rotation=figure.rotation,
        size=figure.size,
        colour=figure.colour,
        orientation=figure.orientation,
    )


# ============================================================
# BOUNDARY MOVEMENT
# ============================================================

def move_with_boundary(
    figure: Figure,
    dx: int,
    dy: int,
) -> Tuple[Figure, Tuple[int, int]]:

    new_x = figure.x + dx
    new_y = figure.y + dy

    new_dx = dx
    new_dy = dy

    if new_x < 0 or new_x >= GRID_SIZE:
        new_dx = -dx
        new_x = figure.x + new_dx

    if new_y < 0 or new_y >= GRID_SIZE:
        new_dy = -dy
        new_y = figure.y + new_dy

    new_figure = Figure(
        shape=figure.shape,
        x=new_x,
        y=new_y,
        rotation=figure.rotation,
        size=figure.size,
        colour=figure.colour,
        orientation=figure.orientation,
    )

    return new_figure, (new_dx, new_dy)


# ============================================================
# SEQUENCE RULE
# ============================================================

@dataclass(frozen=True)
class SequenceRule:
    movement: Optional[Tuple[int, int]] = None
    rotation_step: Optional[int] = None
    colour_cycle: Optional[Tuple[str, ...]] = None
    size_step: Optional[int] = None
    orientation_cycle: Optional[Tuple[str, ...]] = None
    shape_cycle: Optional[Tuple[str, ...]] = None
    boundary: str = "stop"

    def signature(self) -> Tuple:
        return (
            self.movement,
            self.rotation_step,
            self.colour_cycle,
            self.size_step,
            self.orientation_cycle,
            self.shape_cycle,
            self.boundary,
        )


# ============================================================
# APPLY ONE RULE
# ============================================================

def apply_rule(
    figure: Figure,
    rule: SequenceRule,
    step_index: int,
    direction: Optional[Tuple[int, int]] = None,
) -> Tuple[Figure, Optional[Tuple[int, int]]]:

    current_direction = direction

    # Movement
    if rule.movement is not None:

        dx, dy = (
            current_direction
            if current_direction is not None
            else rule.movement
        )

        if rule.boundary == "bounce":

            figure, current_direction = move_with_boundary(
                figure,
                dx,
                dy,
            )

        elif rule.boundary == "stop":

            new_x = figure.x + dx
            new_y = figure.y + dy

            if (
                0 <= new_x < GRID_SIZE
                and 0 <= new_y < GRID_SIZE
            ):
                figure = move(
                    figure,
                    dx,
                    dy,
                )

        else:

            figure = move(
                figure,
                dx,
                dy,
            )

    # Rotation
    if rule.rotation_step is not None:

        figure = rotate(
            figure,
            rule.rotation_step,
        )

    # Colour
    if rule.colour_cycle:

        colour_index = step_index % len(rule.colour_cycle)

        figure = change_colour(
            figure,
            rule.colour_cycle[colour_index],
        )

    # Size
    if rule.size_step is not None:

        new_size = figure.size + rule.size_step

        new_size = max(
            1,
            min(3, new_size),
        )

        figure = change_size(
            figure,
            new_size,
        )

    # Orientation
    if rule.orientation_cycle:

        orientation_index = (
            step_index % len(rule.orientation_cycle)
        )

        figure = change_orientation(
            figure,
            rule.orientation_cycle[
                orientation_index
            ],
        )

    # Shape
    if rule.shape_cycle:

        shape_index = step_index % len(rule.shape_cycle)

        figure = change_shape(
            figure,
            rule.shape_cycle[
                shape_index
            ],
        )

    return figure, current_direction


# ============================================================
# GENERATE SEQUENCE
# ============================================================

def generate_sequence(
    start_figure: Figure,
    rule: SequenceRule,
    length: int = 4,
) -> List[Figure]:

    sequence = [start_figure]

    direction = rule.movement

    for step in range(1, length):

        next_figure, direction = apply_rule(
            sequence[-1],
            rule,
            step,
            direction,
        )

        sequence.append(next_figure)

    return sequence


# ============================================================
# GET NEXT FIGURE
# ============================================================

def get_next_figure(
    sequence: List[Figure],
    rule: SequenceRule,
) -> Figure:

    if not sequence:
        raise ValueError(
            "Sequence cannot be empty."
        )

    direction = rule.movement

    for step in range(1, len(sequence) + 1):

        if step < len(sequence):

            _, direction = apply_rule(
                sequence[step - 1],
                rule,
                step,
                direction,
            )

    next_figure, _ = apply_rule(
        sequence[-1],
        rule,
        len(sequence),
        direction,
    )

    return next_figure


# ============================================================
# DISTRACTORS
# ============================================================

def create_distractors(
    correct_answer: Figure,
    rule: SequenceRule,
    sequence: List[Figure],
    count: int = 3,
) -> List[Figure]:
    """
    Create visually distinct wrong answers.

    The distractor engine is deliberately broader than the active rule.
    For families such as shape_cycle or colour_cycle, the active attribute
    may already occupy every possible state in the visible sequence, so
    distractors must use secondary attributes such as size, orientation,
    rotation, colour, or position.

    A candidate is accepted only when:
      - it is not the correct answer
      - it is not already visible in the sequence
      - it remains inside the 5x5 grid
      - its rendered SVG is different from every selected option
    """

    distractors: List[Figure] = []
    candidates: List[Figure] = []

    def add_candidate(candidate: Figure) -> None:
        candidates.append(candidate)

    # --------------------------------------------------------
    # 1. Rule-specific alternatives
    # --------------------------------------------------------

    if rule.movement is not None:

        dx, dy = rule.movement

        add_candidate(
            move(correct_answer, -dx, -dy)
        )

        add_candidate(
            move(correct_answer, dy, dx)
        )

        add_candidate(
            move(correct_answer, -dy, -dx)
        )

    if rule.rotation_step is not None:

        for rotation in (
            90,
            -90,
            180,
        ):
            add_candidate(
                rotate(
                    correct_answer,
                    rotation,
                )
            )

    if rule.colour_cycle:

        for colour in COLOURS:

            if colour != correct_answer.colour:

                add_candidate(
                    change_colour(
                        correct_answer,
                        colour,
                    )
                )

    if rule.shape_cycle:

        for shape in SHAPES:

            if shape != correct_answer.shape:

                add_candidate(
                    change_shape(
                        correct_answer,
                        shape,
                    )
                )

    if rule.orientation_cycle:

        for orientation in ORIENTATIONS:

            if orientation != correct_answer.orientation:

                add_candidate(
                    change_orientation(
                        correct_answer,
                        orientation,
                    )
                )

    # --------------------------------------------------------
    # 2. Size alternatives
    # --------------------------------------------------------

    for size in (
        1,
        2,
        3,
    ):

        if size != correct_answer.size:

            add_candidate(
                change_size(
                    correct_answer,
                    size,
                )
            )

    # --------------------------------------------------------
    # 3. Rotation alternatives even for non-rotation families
    # --------------------------------------------------------

    for rotation in (
        90,
        -90,
        180,
    ):

        add_candidate(
            rotate(
                correct_answer,
                rotation,
            )
        )

    # --------------------------------------------------------
    # 4. Orientation alternatives
    # --------------------------------------------------------

    for orientation in ORIENTATIONS:

        if orientation != correct_answer.orientation:

            add_candidate(
                change_orientation(
                    correct_answer,
                    orientation,
                )
            )

    # --------------------------------------------------------
    # 5. Colour alternatives
    # --------------------------------------------------------

    for colour in COLOURS:

        if colour != correct_answer.colour:

            add_candidate(
                change_colour(
                    correct_answer,
                    colour,
                )
            )

    # --------------------------------------------------------
    # 6. Shape alternatives
    # --------------------------------------------------------

    for shape in SHAPES:

        if shape != correct_answer.shape:

            add_candidate(
                change_shape(
                    correct_answer,
                    shape,
                )
            )

    # --------------------------------------------------------
    # 7. Position alternatives
    # --------------------------------------------------------

    position_offsets = (
        (1, 0),
        (-1, 0),
        (0, 1),
        (0, -1),
        (1, 1),
        (-1, -1),
        (1, -1),
        (-1, 1),
    )

    for dx, dy in position_offsets:

        candidate_x = correct_answer.x + dx
        candidate_y = correct_answer.y + dy

        if (
            0 <= candidate_x < GRID_SIZE
            and 0 <= candidate_y < GRID_SIZE
        ):

            add_candidate(
                Figure(
                    shape=correct_answer.shape,
                    x=candidate_x,
                    y=candidate_y,
                    rotation=correct_answer.rotation,
                    size=correct_answer.size,
                    colour=correct_answer.colour,
                    orientation=correct_answer.orientation,
                )
            )

    # --------------------------------------------------------
    # 8. Validate candidate uniqueness visually
    # --------------------------------------------------------

    correct_signature = (
        correct_answer.signature()
    )

    sequence_signatures = {
        figure.signature()
        for figure in sequence
    }

    seen_signatures = set()
    seen_svgs = set()

    for candidate in candidates:

        signature = candidate.signature()

        if signature == correct_signature:
            continue

        if signature in sequence_signatures:
            continue

        if signature in seen_signatures:
            continue

        if not (
            0 <= candidate.x < GRID_SIZE
            and 0 <= candidate.y < GRID_SIZE
        ):
            continue

        try:
            candidate_svg = figure_to_svg(
                candidate
            )
        except (
            ValueError,
            TypeError,
        ):
            continue

        if candidate_svg in seen_svgs:
            continue

        seen_signatures.add(signature)
        seen_svgs.add(candidate_svg)
        distractors.append(candidate)

        if len(distractors) >= count:
            break

    return distractors

# ============================================================
# ANSWER OPTIONS
# ============================================================

def create_answer_options(
    correct_answer: Figure,
    distractors: List[Figure],
) -> Tuple[List[Tuple[str, Figure]], str]:

    options = [
        ("A", correct_answer),
        *[
            (chr(66 + index), figure)
            for index, figure in enumerate(distractors)
        ],
    ]

    random.shuffle(options)

    labelled_options = []

    correct_label = ""

    for index, (_, figure) in enumerate(options):

        label = chr(65 + index)

        labelled_options.append(
            (label, figure)
        )

        if figure.signature() == correct_answer.signature():

            correct_label = label

    return labelled_options, correct_label


# ============================================================
# PATTERN SIGNATURE
# ============================================================

def get_pattern_signature(
    sequence: List[Figure],
    answer: Figure,
) -> str:

    payload = (
        tuple(
            figure.signature()
            for figure in sequence
        ),
        answer.signature(),
    )

    raw = repr(payload).encode("utf-8")

    return hashlib.sha256(raw).hexdigest()


def get_rule_family_signature(
    rule: SequenceRule,
) -> Tuple:

    return (
        rule.movement,
        rule.rotation_step,
        bool(rule.colour_cycle),
        rule.size_step,
        bool(rule.orientation_cycle),
        bool(rule.shape_cycle),
        rule.boundary,
    )


# ============================================================
# PATTERN REGISTRIES
# ============================================================

REGISTERED_PATTERNS = set()

REGISTERED_PATTERN_FAMILIES = set()


def is_unique_pattern(
    sequence: List[Figure],
    answer: Figure,
) -> bool:

    signature = get_pattern_signature(
        sequence,
        answer,
    )

    return signature not in REGISTERED_PATTERNS


def register_pattern(
    sequence: List[Figure],
    answer: Figure,
) -> None:

    signature = get_pattern_signature(
        sequence,
        answer,
    )

    REGISTERED_PATTERNS.add(signature)


def is_similar_pattern(
    rule: SequenceRule,
) -> bool:

    family_signature = get_rule_family_signature(
        rule
    )

    return family_signature in REGISTERED_PATTERN_FAMILIES


def register_pattern_family(
    rule: SequenceRule,
) -> None:

    REGISTERED_PATTERN_FAMILIES.add(
        get_rule_family_signature(rule)
    )


# ============================================================
# DIFFICULTY
# ============================================================

def calculate_pattern_complexity(
    rule: SequenceRule,
) -> int:

    complexity = 0

    if rule.movement is not None:
        complexity += 1

    if rule.rotation_step is not None:
        complexity += 1

    if rule.colour_cycle:
        complexity += 1

    if rule.size_step is not None:
        complexity += 1

    if rule.orientation_cycle:
        complexity += 1

    if rule.shape_cycle:
        complexity += 1

    if rule.boundary != "stop":
        complexity += 1

    return complexity


def validate_difficulty(
    rule: SequenceRule,
    difficulty: str,
) -> bool:

    complexity = calculate_pattern_complexity(
        rule
    )

    if difficulty == "easy":

        return complexity == 1

    if difficulty == "medium":

        return complexity in (2, 3)

    if difficulty == "hard":

        return complexity >= 4

    return False


# ============================================================
# RULE HELPERS
# ============================================================

def progressive_move(
    start: int,
    step: int,
) -> Tuple[int, int]:

    return (
        start + step,
        0,
    )


def alternating_move(
    step: int,
) -> Tuple[int, int]:

    if step % 2 == 0:
        return (1, 0)

    return (-1, 0)


# ============================================================
# CYCLE
# ============================================================

@dataclass(frozen=True)
class Cycle:
    values: Tuple[Any, ...]

    def get(
        self,
        index: int,
    ) -> Any:

        if not self.values:

            raise ValueError(
                "Cycle cannot be empty."
            )

        return self.values[
            index % len(self.values)
        ]


def apply_cycle(
    value: Any,
    cycle: Cycle,
    index: int,
) -> Any:

    return cycle.get(index)


# ============================================================
# RULE SET
# ============================================================

@dataclass(frozen=True)
class RuleSet:
    movement: Optional[Tuple[int, int]] = None
    rotation_step: Optional[int] = None
    colour_cycle: Optional[Tuple[str, ...]] = None
    size_step: Optional[int] = None
    orientation_cycle: Optional[Tuple[str, ...]] = None
    shape_cycle: Optional[Tuple[str, ...]] = None
    boundary: str = "stop"

    def signature(self) -> Tuple:

        return (
            self.movement,
            self.rotation_step,
            self.colour_cycle,
            self.size_step,
            self.orientation_cycle,
            self.shape_cycle,
            self.boundary,
        )


def apply_rule_set(
    figure: Figure,
    rules: RuleSet,
    step_index: int,
    direction: Optional[Tuple[int, int]] = None,
) -> Tuple[Figure, Optional[Tuple[int, int]]]:

    sequence_rule = SequenceRule(
        movement=rules.movement,
        rotation_step=rules.rotation_step,
        colour_cycle=rules.colour_cycle,
        size_step=rules.size_step,
        orientation_cycle=rules.orientation_cycle,
        shape_cycle=rules.shape_cycle,
        boundary=rules.boundary,
    )

    return apply_rule(
        figure,
        sequence_rule,
        step_index,
        direction,
    )


def generate_rule_set_sequence(
    start_figure: Figure,
    rules: RuleSet,
    length: int = 4,
) -> List[Figure]:

    sequence = [start_figure]

    direction = rules.movement

    for step in range(1, length):

        next_figure, direction = apply_rule_set(
            sequence[-1],
            rules,
            step,
            direction,
        )

        sequence.append(next_figure)

    return sequence


def get_next_figure_from_rule_set(
    sequence: List[Figure],
    rules: RuleSet,
) -> Figure:

    if not sequence:
        raise ValueError(
            "Sequence cannot be empty."
        )

    direction = rules.movement

    for step in range(1, len(sequence)):

        _, direction = apply_rule_set(
            sequence[step - 1],
            rules,
            step,
            direction,
        )

    next_figure, _ = apply_rule_set(
        sequence[-1],
        rules,
        len(sequence),
        direction,
    )

    return next_figure


# ============================================================
# DISPLAY PREPARATION
# ============================================================

def prepare_sequence_for_display(
    sequence: List[Figure],
) -> List[Figure]:

    if len(sequence) < 2:

        raise ValueError(
            "Sequence must contain at least 2 figures."
        )

    # Last figure is hidden because it is the answer.
    return sequence[:-1]


# ============================================================
# SVG RENDERER
# ============================================================

def figure_to_svg(
    figure: Figure,
    width: int = 120,
    height: int = 120,
) -> str:
    """
    Render one Figure as an SVG.

    The logical Figure position is mapped to a 5x5 grid so that
    movement is visible. Orientation is also rendered explicitly
    using a small directional marker.
    """

    if not 0 <= figure.x < GRID_SIZE:
        raise ValueError(
            f"Figure x-coordinate out of bounds: {figure.x}"
        )

    if not 0 <= figure.y < GRID_SIZE:
        raise ValueError(
            f"Figure y-coordinate out of bounds: {figure.y}"
        )

    if width <= 0 or height <= 0:
        raise ValueError(
            "SVG width and height must be positive."
        )

    margin = min(width, height) * 0.10

    usable_width = width - (2 * margin)
    usable_height = height - (2 * margin)

    cell_width = usable_width / GRID_SIZE
    cell_height = usable_height / GRID_SIZE

    cx = (
        margin
        + ((figure.x + 0.5) * cell_width)
    )

    cy = (
        margin
        + ((figure.y + 0.5) * cell_height)
    )

    # Keep all three supported sizes visually distinct.
    #
    # size=1 -> 12% of the cell
    # size=2 -> 24% of the cell
    # size=3 -> 36% of the cell
    #
    # The previous renderer used 0.28 * size with a 0.38 cap,
    # which caused size=2 and size=3 to render at exactly the
    # same visual size.
    base_size = (
        min(cell_width, cell_height)
        * 0.12
        * figure.size
    )

    max_size = (
        min(cell_width, cell_height)
        * 0.36
    )

    base_size = min(
        base_size,
        max_size,
    )

    transform = (
        f"rotate("
        f"{figure.rotation} "
        f"{cx:.2f} "
        f"{cy:.2f}"
        f")"
    )

    if figure.shape == "circle":

        shape = (
            f'<circle '
            f'cx="{cx:.2f}" '
            f'cy="{cy:.2f}" '
            f'r="{base_size:.2f}" '
            f'fill="{figure.colour}" />'
        )

    elif figure.shape == "square":

        shape = (
            f'<rect '
            f'x="{cx - base_size:.2f}" '
            f'y="{cy - base_size:.2f}" '
            f'width="{base_size * 2:.2f}" '
            f'height="{base_size * 2:.2f}" '
            f'fill="{figure.colour}" />'
        )

    elif figure.shape == "triangle":

        points = (
            f"{cx:.2f},{cy - base_size:.2f} "
            f"{cx + base_size:.2f},{cy + base_size:.2f} "
            f"{cx - base_size:.2f},{cy + base_size:.2f}"
        )

        shape = (
            f'<polygon '
            f'points="{points}" '
            f'fill="{figure.colour}" />'
        )

    elif figure.shape == "diamond":

        points = (
            f"{cx:.2f},{cy - base_size:.2f} "
            f"{cx + base_size:.2f},{cy:.2f} "
            f"{cx:.2f},{cy + base_size:.2f} "
            f"{cx - base_size:.2f},{cy:.2f}"
        )

        shape = (
            f'<polygon '
            f'points="{points}" '
            f'fill="{figure.colour}" />'
        )

    elif figure.shape == "hexagon":

        points = []

        for i in range(6):

            angle = math.radians(
                60 * i
            )

            x = (
                cx
                + base_size
                * math.cos(angle)
            )

            y = (
                cy
                + base_size
                * math.sin(angle)
            )

            points.append(
                f"{x:.2f},{y:.2f}"
            )

        shape = (
            f'<polygon '
            f'points="{" ".join(points)}" '
            f'fill="{figure.colour}" />'
        )

    else:

        raise ValueError(
            f"Unsupported shape: {figure.shape}"
        )

    # Orientation is represented explicitly with a small line marker.
    # It remains inside the same logical cell and rotates with the figure.
    marker_half = base_size * 0.72

    # Orientation is represented by an internal direction marker.
    # Eight directions make the pure orientation family capable of
    # producing at least five consecutive visually distinct states.
    orientation_vectors = {
        "horizontal": (1.0, 0.0),
        "diagonal_down": (0.7071, 0.7071),
        "vertical": (0.0, 1.0),
        "diagonal_up": (0.7071, -0.7071),
        "horizontal_reverse": (-1.0, 0.0),
        "diagonal_up_reverse": (-0.7071, -0.7071),
        "vertical_reverse": (0.0, -1.0),
        "diagonal_down_reverse": (-0.7071, 0.7071),
    }

    vx, vy = orientation_vectors.get(
        figure.orientation,
        orientation_vectors["horizontal"],
    )

    marker = (
        f'<line '
        f'x1="{cx - vx * marker_half:.2f}" '
        f'y1="{cy - vy * marker_half:.2f}" '
        f'x2="{cx + vx * marker_half:.2f}" '
        f'y2="{cy + vy * marker_half:.2f}" '
        f'stroke="{figure.colour}" '
        f'stroke-width="2" />'
    )

    return (
        f'<svg '
        f'xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" '
        f'height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'<g transform="{transform}">'
        f'{shape}'
        f'{marker}'
        f'</g>'
        f'</svg>'
    )

# ============================================================
# RENDER SEQUENCE
# ============================================================

def render_sequence(
    sequence: List[Figure],
) -> List[str]:

    visible_sequence = (
        prepare_sequence_for_display(
            sequence
        )
    )

    return [
        figure_to_svg(figure)
        for figure in visible_sequence
    ]


def render_answer_options(
    options: List[Tuple[str, Figure]],
) -> Dict[str, str]:

    return {
        label: figure_to_svg(figure)
        for label, figure in options
    }


# ============================================================
# QUESTION BUILDER
# ============================================================

def build_figure_question(
    start_figure: Figure,
    rule: SequenceRule,
    difficulty: str,
    sequence_length: int = 4,
) -> Dict[str, Any]:

    sequence = generate_sequence(
        start_figure,
        rule,
        sequence_length + 1,
    )

    answer = sequence[-1]

    distractors = create_distractors(
        answer,
        rule,
        sequence,
        count=3,
    )

    options, correct_label = create_answer_options(
        answer,
        distractors,
    )

    return {
        "category": "figure_sequence",
        "difficulty": difficulty,
        "question_text": "Which figure comes next?",
        "sequence": render_sequence(sequence),
        "options": render_answer_options(options),
        "correct_answer": correct_label,
        "answer_figure": answer,
        "sequence_figures": sequence[:-1],
        "rule_signature": rule.signature(),
    }


# ============================================================
# QUESTION VALIDATOR
# ============================================================

def validate_figure_question(
    question: Dict[str, Any],
) -> Tuple[bool, List[str]]:

    errors = []

    sequence = question.get(
        "sequence_figures"
    )

    answer = question.get(
        "answer_figure"
    )

    options = question.get(
        "options"
    )

    correct_label = question.get(
        "correct_answer"
    )

    rule_signature = question.get(
        "rule_signature"
    )

    # --------------------------------------------------------
    # Basic fields
    # --------------------------------------------------------

    if not sequence:

        errors.append(
            "Sequence is missing."
        )

    if answer is None:

        errors.append(
            "Correct answer figure is missing."
        )

    if not options:

        errors.append(
            "Answer options are missing."
        )

    if not correct_label:

        errors.append(
            "Correct answer label is missing."
        )

    if rule_signature is None:

        errors.append(
            "Rule signature is missing."
        )

    if errors:

        return False, errors

    # --------------------------------------------------------
    # Sequence length
    # --------------------------------------------------------

    if len(sequence) < 3:

        errors.append(
            "Sequence must contain at least 3 visible figures."
        )

    # --------------------------------------------------------
    # Figure validity
    # --------------------------------------------------------

    all_figures = list(sequence) + [answer]

    for index, figure in enumerate(all_figures):

        if not (
            0 <= figure.x < GRID_SIZE
        ):

            errors.append(
                f"Figure {index} has invalid x position."
            )

        if not (
            0 <= figure.y < GRID_SIZE
        ):

            errors.append(
                f"Figure {index} has invalid y position."
            )

        if figure.shape not in SHAPES:

            errors.append(
                f"Figure {index} has invalid shape."
            )

        if figure.colour not in COLOURS:

            errors.append(
                f"Figure {index} has invalid colour."
            )

        if figure.rotation not in ROTATIONS:

            errors.append(
                f"Figure {index} has invalid rotation."
            )

        if figure.orientation not in ORIENTATIONS:

            errors.append(
                f"Figure {index} has invalid orientation."
            )

        if figure.size not in (1, 2, 3):

            errors.append(
                f"Figure {index} has invalid size."
            )

    # --------------------------------------------------------
    # No repeated visible figures
    # --------------------------------------------------------

    signatures = [
        figure.signature()
        for figure in sequence
    ]

    if len(signatures) != len(set(signatures)):

        errors.append(
            "Sequence contains repeated figures."
        )

    # --------------------------------------------------------
    # Answer should not already appear
    # --------------------------------------------------------

    if answer.signature() in signatures:

        errors.append(
            "Correct answer already appears in the visible sequence."
        )

    # --------------------------------------------------------
    # Options
    # --------------------------------------------------------

    if len(options) != 4:

        errors.append(
            "There must be exactly 4 answer options."
        )

    if correct_label not in options:

        errors.append(
            "Correct answer label does not exist in options."
        )

    # --------------------------------------------------------
    # Option SVG validation
    # --------------------------------------------------------

    for label, svg in options.items():

        if not isinstance(svg, str):

            errors.append(
                f"Option {label} is not an SVG string."
            )

        elif "<svg" not in svg:

            errors.append(
                f"Option {label} does not contain valid SVG."
            )

    # --------------------------------------------------------
    # Option uniqueness
    #
    # SVG uniqueness catches visual duplicates.
    # --------------------------------------------------------

    svg_values = list(options.values())

    if len(svg_values) != len(set(svg_values)):

        errors.append(
            "Two or more answer options are visually identical."
        )

    # --------------------------------------------------------
    # Correct option must represent answer
    # --------------------------------------------------------

    expected_svg = figure_to_svg(
        answer
    )

    if options.get(correct_label) != expected_svg:

        errors.append(
            "Correct answer option does not match the answer figure."
        )

    # --------------------------------------------------------
    # Pattern signature
    # --------------------------------------------------------

    if not is_unique_pattern(
        sequence,
        answer,
    ):

        errors.append(
            "Pattern already exists in registry."
        )

    # --------------------------------------------------------
    # If there are no errors
    # --------------------------------------------------------

    return len(errors) == 0, errors


# ============================================================
# COMPLETE QUESTION BUILDER
# ============================================================

def build_complete_figure_question(
    start_figure: Figure,
    rules: RuleSet,
    difficulty: str,
    sequence_length: int = 4,
) -> Dict[str, Any]:

    sequence = generate_rule_set_sequence(
        start_figure,
        rules,
        sequence_length + 1,
    )

    answer = get_next_figure_from_rule_set(
        sequence[:-1],
        rules,
    )

    # Use the complete RuleSet for distractor generation.
    sequence_rule = SequenceRule(
        movement=rules.movement,
        rotation_step=rules.rotation_step,
        colour_cycle=rules.colour_cycle,
        size_step=rules.size_step,
        orientation_cycle=rules.orientation_cycle,
        shape_cycle=rules.shape_cycle,
        boundary=rules.boundary,
    )

    distractors = create_distractors(
        answer,
        sequence_rule,
        sequence,
        count=3,
    )

    options, correct_label = create_answer_options(
        answer,
        distractors,
    )

    question = {
        "category": "figure_sequence",
        "difficulty": difficulty,
        "question_text": "Which figure comes next?",
        "sequence": render_sequence(sequence),
        "options": render_answer_options(options),
        "correct_answer": correct_label,
        "answer_figure": answer,
        "sequence_figures": sequence[:-1],
        "rule_signature": rules.signature(),
        "rule_family_signature": get_rule_family_signature(
            sequence_rule
        ),
    }

    return question


# ============================================================
# VALIDATED GENERATION PIPELINE
# ============================================================

def generate_validated_question(
    start_figure: Figure,
    rules: RuleSet,
    difficulty: str,
    sequence_length: int = 4,
    max_attempts: int = 20,
) -> Dict[str, Any]:

    last_errors: List[str] = []

    # --------------------------------------------------------
    # Difficulty validation BEFORE generation
    # --------------------------------------------------------

    sequence_rule = SequenceRule(
        movement=rules.movement,
        rotation_step=rules.rotation_step,
        colour_cycle=rules.colour_cycle,
        size_step=rules.size_step,
        orientation_cycle=rules.orientation_cycle,
        shape_cycle=rules.shape_cycle,
        boundary=rules.boundary,
    )

    if not validate_difficulty(
        sequence_rule,
        difficulty,
    ):

        raise ValueError(
            "Rule complexity does not match "
            f"difficulty '{difficulty}'. "
            f"Complexity = "
            f"{calculate_pattern_complexity(sequence_rule)}"
        )

    # --------------------------------------------------------
    # Generate → Validate → Retry
    # --------------------------------------------------------

    for attempt in range(
        1,
        max_attempts + 1,
    ):

        question = build_complete_figure_question(
            start_figure=start_figure,
            rules=rules,
            difficulty=difficulty,
            sequence_length=sequence_length,
        )

        valid, errors = validate_figure_question(
            question
        )

        if valid:

            register_pattern(
                question["sequence_figures"],
                question["answer_figure"],
            )

            register_pattern_family(
                sequence_rule
            )

            question["validation_status"] = "verified"

            question["validation_attempts"] = attempt

            return question

        last_errors = errors

    # --------------------------------------------------------
    # Failed after all attempts
    # --------------------------------------------------------

    raise RuntimeError(
        "Could not generate a valid question "
        f"after {max_attempts} attempts.\n"
        f"Last validation errors: {last_errors}"
    )


# ============================================================
# RANDOM RULE GENERATION
# ============================================================

def random_start_figure() -> Figure:

    return Figure(
        shape=random.choice(SHAPES),
        x=random.randint(0, GRID_SIZE - 1),
        y=random.randint(0, GRID_SIZE - 1),
        rotation=random.choice(ROTATIONS),
        size=random.randint(1, 2),
        colour=random.choice(COLOURS),
        orientation=random.choice(ORIENTATIONS),
    )


def random_easy_rules() -> RuleSet:

    rule_type = random.choice([
        "movement",
        "rotation",
        "colour",
    ])

    if rule_type == "movement":

        return RuleSet(
            movement=random.choice([
                (1, 0),
                (-1, 0),
                (0, 1),
                (0, -1),
            ]),
            boundary="stop",
        )

    if rule_type == "rotation":

        return RuleSet(
            rotation_step=random.choice([
                90,
                -90,
                180,
            ])
        )

    return RuleSet(
        colour_cycle=random.choice([
            ("black", "blue", "green"),
            ("red", "blue", "red"),
            ("green", "orange", "purple"),
        ])
    )


def random_medium_rules() -> RuleSet:

    rule = random.choice([
        RuleSet(
            movement=random.choice([
                (1, 0),
                (-1, 0),
                (0, 1),
                (0, -1),
            ]),
            rotation_step=random.choice([
                90,
                -90,
            ]),
            boundary="stop",
        ),

        RuleSet(
            movement=random.choice([
                (1, 0),
                (-1, 0),
            ]),
            colour_cycle=random.choice([
                ("black", "blue", "green"),
                ("red", "orange", "purple"),
            ]),
            boundary="stop",
        ),

        RuleSet(
            rotation_step=90,
            colour_cycle=random.choice([
                ("black", "blue", "green"),
                ("red", "green", "blue"),
            ]),
        ),

        RuleSet(
            movement=(1, 0),
            shape_cycle=(
                "circle",
                "square",
                "triangle",
            ),
            boundary="stop",
        ),
    ])

    return rule


def random_hard_rules() -> RuleSet:

    return random.choice([
        RuleSet(
            movement=(1, 0),
            rotation_step=90,
            colour_cycle=(
                "black",
                "blue",
                "green",
            ),
            shape_cycle=(
                "circle",
                "triangle",
                "diamond",
            ),
            boundary="stop",
        ),

        RuleSet(
            movement=(1, 0),
            rotation_step=90,
            colour_cycle=(
                "red",
                "blue",
                "green",
            ),
            size_step=1,
            boundary="stop",
        ),

        RuleSet(
            movement=(1, 0),
            rotation_step=90,
            colour_cycle=(
                "black",
                "purple",
                "orange",
            ),
            orientation_cycle=(
                "horizontal",
                "vertical",
            ),
            shape_cycle=(
                "circle",
                "square",
                "triangle",
            ),
            boundary="stop",
        ),
    ])


# ============================================================
# RANDOM VALIDATED QUESTION
# ============================================================

def generate_random_validated_question(
    difficulty: str = "medium",
    max_attempts: int = 50,
) -> Dict[str, Any]:

    for _ in range(max_attempts):

        start = random_start_figure()

        if difficulty == "easy":

            rules = random_easy_rules()

        elif difficulty == "medium":

            rules = random_medium_rules()

        elif difficulty == "hard":

            rules = random_hard_rules()

        else:

            raise ValueError(
                "Difficulty must be "
                "'easy', 'medium', or 'hard'."
            )

        # ----------------------------------------------------
        # Avoid starting too close to a boundary for movement
        # based questions.
        # ----------------------------------------------------

        if rules.movement is not None:

            dx, dy = rules.movement

            if dx > 0:
                start = Figure(
                    **{
                        **start.__dict__,
                        "x": random.randint(
                            0,
                            GRID_SIZE - 2,
                        ),
                    }
                )

            elif dx < 0:
                start = Figure(
                    **{
                        **start.__dict__,
                        "x": random.randint(
                            1,
                            GRID_SIZE - 1,
                        ),
                    }
                )

            if dy > 0:
                start = Figure(
                    **{
                        **start.__dict__,
                        "y": random.randint(
                            0,
                            GRID_SIZE - 2,
                        ),
                    }
                )

            elif dy < 0:
                start = Figure(
                    **{
                        **start.__dict__,
                        "y": random.randint(
                            1,
                            GRID_SIZE - 1,
                        ),
                    }
                )

        try:

            return generate_validated_question(
                start_figure=start,
                rules=rules,
                difficulty=difficulty,
                sequence_length=4,
            )

        except (
            ValueError,
            RuntimeError,
        ):

            continue

    raise RuntimeError(
        "Unable to generate a random validated "
        f"{difficulty} question."
    )


# ============================================================
# BATCH GENERATION TEST
# ============================================================

def generate_batch(
    count: int,
    difficulty: str,
) -> List[Dict[str, Any]]:

    questions = []

    for index in range(count):

        question = generate_random_validated_question(
            difficulty=difficulty
        )

        questions.append(question)

        print(
            f"[{index + 1}/{count}] "
            f"{difficulty.upper()} question verified"
        )

    return questions


# ============================================================
# MAIN TEST
# ============================================================



def run_svg_size_regression_test() -> None:
    """
    Verify that size 1, 2 and 3 render as three distinct SVGs.
    """

    figures = [
        Figure(
            shape="square",
            x=2,
            y=2,
            rotation=0,
            size=size,
            colour="black",
            orientation="horizontal",
        )
        for size in (1, 2, 3)
    ]

    rendered = [
        figure_to_svg(figure)
        for figure in figures
    ]

    assert len(set(rendered)) == 3, (
        "Figure sizes 1, 2 and 3 are not visually distinct."
    )

    print(
        "SVG SIZE REGRESSION TEST PASSED"
    )




def run_orientation_svg_regression_test() -> None:
    """Verify all eight orientation states render distinctly."""

    figure = Figure(
        shape="triangle",
        x=2,
        y=2,
        rotation=0,
        size=2,
        colour="black",
        orientation="horizontal",
    )

    rendered = [
        figure_to_svg(
            Figure(
                shape=figure.shape,
                x=figure.x,
                y=figure.y,
                rotation=figure.rotation,
                size=figure.size,
                colour=figure.colour,
                orientation=orientation,
            )
        )
        for orientation in ORIENTATIONS
    ]

    assert len(rendered) == 8
    assert len(set(rendered)) == 8, (
        "Orientation states are not visually distinct."
    )

    print("ORIENTATION SVG REGRESSION TEST PASSED")


if __name__ == "__main__":


    run_orientation_svg_regression_test()
    run_svg_size_regression_test()
    print("=" * 60)
    print("dMAT FIGURE SEQUENCE GENERATOR")
    print("=" * 60)

    # --------------------------------------------------------
    # Basic deterministic test
    # --------------------------------------------------------

    start = Figure(
        shape="triangle",
        x=0,
        y=2,
        rotation=0,
        size=1,
        colour="black",
        orientation="horizontal",
    )

    rules = RuleSet(
        movement=(1, 0),
        rotation_step=90,
        colour_cycle=(
            "black",
            "blue",
            "green",
        ),
        boundary="stop",
    )

    question = generate_validated_question(
        start_figure=start,
        rules=rules,
        difficulty="medium",
        sequence_length=4,
    )

    print("\nCategory:")
    print(question["category"])

    print("\nDifficulty:")
    print(question["difficulty"])

    print("\nQuestion:")
    print(question["question_text"])

    print("\nSequence:")
    for index, svg in enumerate(
        question["sequence"],
        start=1,
    ):

        print(
            f"{index}. {svg}"
        )

    print("\nOptions:")

    for label, svg in question[
        "options"
    ].items():

        print(
            f"{label}. {svg}"
        )

    print("\nCorrect Answer:")
    print(
        question["correct_answer"]
    )

    print("\nAnswer Figure:")
    print(
        question["answer_figure"].signature()
    )

    print("\nRule Signature:")
    print(
        question["rule_signature"]
    )

    print("\nValidation Status:")
    print(
        question["validation_status"]
    )

    print("\nValidation Attempts:")
    print(
        question["validation_attempts"]
    )

    # --------------------------------------------------------
    # Random batch test
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("RANDOM BATCH TEST")
    print("=" * 60)

    for difficulty in (
        "easy",
        "medium",
        "hard",
    ):

        print(
            f"\nGenerating 5 "
            f"{difficulty.upper()} questions..."
        )

        try:

            batch = generate_batch(
                count=5,
                difficulty=difficulty,
            )

            print(
                f"SUCCESS: "
                f"{len(batch)} verified questions."
            )

        except Exception as error:

            print(
                f"FAILED: {error}"
            )

    print("\n" + "=" * 60)
    print("TEST COMPLETE")
    print("=" * 60)