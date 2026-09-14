"""
dMAT Figure Sequence Engine

Deterministic engine for generating and validating
original Figure Sequence practice questions.
"""

from dataclasses import dataclass
import math


# ============================================================
# CORE FIGURE OBJECT
# ============================================================

@dataclass(frozen=True)
class Figure:
    """
    Represents one figure in a sequence.

    Every property is explicit so the generator
    can create, compare, validate and render
    figures deterministically.
    """

    shape: str
    x: int
    y: int
    rotation: int = 0
    size: int = 1
    colour: str = "black"
    orientation: str = "horizontal"

    def signature(self) -> tuple:
        """
        Unique structural representation of this figure.
        Used for duplicate detection.
        """

        return (
            self.shape,
            self.x,
            self.y,
            self.rotation % 360,
            self.size,
            self.colour,
            self.orientation,
        )


# ============================================================
# SUPPORTED VALUES
# ============================================================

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
    "orange",
    "purple",
)

ORIENTATIONS = (
    "horizontal",
    "vertical",
)

ROTATIONS = (
    0,
    45,
    90,
    135,
    180,
    225,
    270,
    315,
)


# ============================================================
# BASIC TRANSFORMATIONS
# ============================================================

def move(
    figure: Figure,
    dx: int,
    dy: int,
    grid_size: int = 5,
) -> Figure:
    """
    Move a figure by dx, dy inside a square grid.
    """

    new_x = figure.x + dx
    new_y = figure.y + dy

    if not 0 <= new_x < grid_size:
        raise ValueError(
            "Figure would leave the grid."
        )

    if not 0 <= new_y < grid_size:
        raise ValueError(
            "Figure would leave the grid."
        )

    return Figure(
        shape=figure.shape,
        x=new_x,
        y=new_y,
        rotation=figure.rotation,
        size=figure.size,
        colour=figure.colour,
        orientation=figure.orientation,
    )


def rotate(
    figure: Figure,
    degrees: int,
) -> Figure:
    """
    Rotate a figure clockwise by the given number of degrees.
    """

    new_rotation = (
        figure.rotation + degrees
    ) % 360

    return Figure(
        shape=figure.shape,
        x=figure.x,
        y=figure.y,
        rotation=new_rotation,
        size=figure.size,
        colour=figure.colour,
        orientation=figure.orientation,
    )


def change_colour(
    figure: Figure,
    colour: str,
) -> Figure:
    """
    Change the colour of a figure.
    """

    if colour not in COLOURS:
        raise ValueError(
            f"Unsupported colour: {colour}"
        )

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
    """
    Change the size of a figure.

    Supported sizes:
        1 = small
        2 = medium
        3 = large
    """

    if size not in (1, 2, 3):
        raise ValueError(
            "Size must be 1, 2, or 3."
        )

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
    """
    Change the orientation of a figure.
    """

    if orientation not in ORIENTATIONS:
        raise ValueError(
            f"Unsupported orientation: {orientation}"
        )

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
    """
    Change the shape of a figure.
    """

    if shape not in SHAPES:
        raise ValueError(
            f"Unsupported shape: {shape}"
        )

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
    grid_size: int = 5,
    behavior: str = "bounce",
) -> tuple[Figure, int, int]:
    """
    Move a figure while applying a boundary rule.

    Returns:
        new_figure, new_dx, new_dy

    Behaviors:
        stop
        bounce
    """

    if behavior not in (
        "stop",
        "bounce",
    ):
        raise ValueError(
            "Boundary behavior must be 'stop' or 'bounce'."
        )

    new_x = figure.x + dx
    new_y = figure.y + dy

    new_dx = dx
    new_dy = dy

    # Horizontal boundary
    if not 0 <= new_x < grid_size:

        if behavior == "stop":
            new_x = figure.x
            new_dx = 0

        else:
            new_dx = -dx
            new_x = figure.x + new_dx

    # Vertical boundary
    if not 0 <= new_y < grid_size:

        if behavior == "stop":
            new_y = figure.y
            new_dy = 0

        else:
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

    return (
        new_figure,
        new_dx,
        new_dy,
    )


# ============================================================
# LEGACY SEQUENCE RULE
# ============================================================

@dataclass(frozen=True)
class SequenceRule:
    """
    Defines one deterministic rule used to transform
    a figure into the next figure.
    """

    name: str
    dx: int = 0
    dy: int = 0
    rotation_step: int = 0

    colour_cycle: tuple[str, ...] = ()
    shape_cycle: tuple[str, ...] = ()
    size_cycle: tuple[int, ...] = ()
    orientation_cycle: tuple[str, ...] = ()

    boundary_behavior: str = "stop"

    def signature(self) -> tuple:
        """
        Structural identity of the rule.
        """

        return (
            self.name,
            self.dx,
            self.dy,
            self.rotation_step,
            self.colour_cycle,
            self.shape_cycle,
            self.size_cycle,
            self.orientation_cycle,
            self.boundary_behavior,
        )


def apply_rule(
    figure: Figure,
    rule: SequenceRule,
    step_number: int,
    grid_size: int = 5,
) -> Figure:
    """
    Apply a SequenceRule to a figure.

    step_number starts at 1.
    """

    current = figure

    # --------------------------------------------------------
    # 1. Position
    # --------------------------------------------------------

    if rule.dx != 0 or rule.dy != 0:

        if rule.boundary_behavior == "stop":

            current = move(
                current,
                rule.dx,
                rule.dy,
                grid_size,
            )

        else:

            current, _, _ = move_with_boundary(
                current,
                rule.dx,
                rule.dy,
                grid_size,
                rule.boundary_behavior,
            )

    # --------------------------------------------------------
    # 2. Rotation
    # --------------------------------------------------------

    if rule.rotation_step != 0:

        current = rotate(
            current,
            rule.rotation_step,
        )

    # --------------------------------------------------------
    # 3. Colour
    # --------------------------------------------------------

    if rule.colour_cycle:

        colour = rule.colour_cycle[
            step_number
            % len(rule.colour_cycle)
        ]

        current = change_colour(
            current,
            colour,
        )

    # --------------------------------------------------------
    # 4. Shape
    # --------------------------------------------------------

    if rule.shape_cycle:

        shape = rule.shape_cycle[
            step_number
            % len(rule.shape_cycle)
        ]

        current = change_shape(
            current,
            shape,
        )

    # --------------------------------------------------------
    # 5. Size
    # --------------------------------------------------------

    if rule.size_cycle:

        size = rule.size_cycle[
            step_number
            % len(rule.size_cycle)
        ]

        current = change_size(
            current,
            size,
        )

    # --------------------------------------------------------
    # 6. Orientation
    # --------------------------------------------------------

    if rule.orientation_cycle:

        orientation = rule.orientation_cycle[
            step_number
            % len(rule.orientation_cycle)
        ]

        current = change_orientation(
            current,
            orientation,
        )

    return current


def generate_sequence(
    start_figure: Figure,
    rule: SequenceRule,
    length: int = 5,
    grid_size: int = 5,
) -> list[Figure]:
    """
    Generate a deterministic figure sequence.
    """

    if length < 2:
        raise ValueError(
            "Sequence length must be at least 2."
        )

    sequence = [
        start_figure
    ]

    current = start_figure

    for step in range(
        1,
        length,
    ):

        current = apply_rule(
            current,
            rule,
            step,
            grid_size,
        )

        sequence.append(
            current
        )

    return sequence


def get_next_figure(
    sequence: list[Figure],
    rule: SequenceRule,
    grid_size: int = 5,
) -> Figure:
    """
    Generate the correct next figure.
    """

    if not sequence:
        raise ValueError(
            "Sequence cannot be empty."
        )

    return apply_rule(
        sequence[-1],
        rule,
        len(sequence),
        grid_size,
    )


# ============================================================
# ANSWER OPTIONS
# ============================================================

def create_answer_options(
    correct_answer: Figure,
    distractors: list[Figure],
) -> list[Figure]:
    """
    Create four answer choices:
    one correct answer + three distractors.
    """

    if len(distractors) != 3:
        raise ValueError(
            "Exactly 3 distractors are required."
        )

    options = [
        correct_answer,
        *distractors,
    ]

    signatures = [
        figure.signature()
        for figure in options
    ]

    if len(set(signatures)) != 4:
        raise ValueError(
            "Answer options must be unique."
        )

    return options


def create_distractors(
    correct: Figure,
    rule: SequenceRule,
) -> list[Figure]:
    """
    Create three deterministic distractors.

    Each distractor represents a plausible mistake.
    """

    distractors = []

    # --------------------------------------------------------
    # Distractor 1:
    # Correct position but previous rotation.
    # --------------------------------------------------------

    wrong_rotation = Figure(
        shape=correct.shape,
        x=correct.x,
        y=correct.y,
        rotation=(
            correct.rotation
            - rule.rotation_step
        ) % 360,
        size=correct.size,
        colour=correct.colour,
        orientation=correct.orientation,
    )

    distractors.append(
        wrong_rotation
    )

    # --------------------------------------------------------
    # Distractor 2:
    # Correct rotation but previous position.
    # --------------------------------------------------------

    wrong_x = (
        correct.x - rule.dx
    )

    wrong_y = (
        correct.y - rule.dy
    )

    if wrong_x < 0:
        wrong_x = correct.x + 1

    if wrong_y < 0:
        wrong_y = correct.y + 1

    wrong_position = Figure(
        shape=correct.shape,
        x=wrong_x,
        y=wrong_y,
        rotation=correct.rotation,
        size=correct.size,
        colour=correct.colour,
        orientation=correct.orientation,
    )

    distractors.append(
        wrong_position
    )

    # --------------------------------------------------------
    # Distractor 3:
    # Different shape.
    # --------------------------------------------------------

    alternative_shape = next(
        shape
        for shape in SHAPES
        if shape != correct.shape
    )

    wrong_shape = Figure(
        shape=alternative_shape,
        x=correct.x,
        y=correct.y,
        rotation=correct.rotation,
        size=correct.size,
        colour=correct.colour,
        orientation=correct.orientation,
    )

    distractors.append(
        wrong_shape
    )

    # --------------------------------------------------------
    # Remove accidental duplicates.
    # --------------------------------------------------------

    unique = []
    signatures = set()

    for figure in distractors:

        signature = figure.signature()

        if (
            signature != correct.signature()
            and signature not in signatures
        ):

            unique.append(
                figure
            )

            signatures.add(
                signature
            )

    if len(unique) != 3:
        raise ValueError(
            "Could not create three unique distractors."
        )

    return unique


# ============================================================
# BASIC QUESTION BUILDER
# ============================================================

def build_figure_question(
    start_figure: Figure,
    rule: SequenceRule,
    difficulty: str = "medium",
    sequence_length: int = 5,
) -> dict:
    """
    Build one Figure Sequence question.
    """

    if difficulty not in (
        "easy",
        "medium",
        "hard",
    ):
        raise ValueError(
            "Difficulty must be easy, medium, or hard."
        )

    sequence = generate_sequence(
        start_figure=start_figure,
        rule=rule,
        length=sequence_length,
    )

    correct_answer = get_next_figure(
        sequence=sequence,
        rule=rule,
    )

    distractors = create_distractors(
        correct=correct_answer,
        rule=rule,
    )

    options = create_answer_options(
        correct_answer=correct_answer,
        distractors=distractors,
    )

    return {
        "category": "figure_sequence",
        "difficulty": difficulty,
        "sequence": sequence,
        "correct_answer": correct_answer,
        "options": options,
        "rule_signature": rule.signature(),
    }


# ============================================================
# QUESTION VALIDATION
# ============================================================

def validate_figure_question(
    question: dict,
) -> tuple[bool, list[str]]:
    """
    Validate a generated Figure Sequence question.

    Returns:
        (is_valid, errors)
    """

    errors = []

    # --------------------------------------------------------
    # Basic fields
    # --------------------------------------------------------

    if question.get(
        "category"
    ) != "figure_sequence":

        errors.append(
            "Invalid category."
        )

    if question.get(
        "difficulty"
    ) not in (
        "easy",
        "medium",
        "hard",
    ):

        errors.append(
            "Invalid difficulty."
        )

    # --------------------------------------------------------
    # Sequence validation
    # --------------------------------------------------------

    sequence = question.get(
        "sequence",
        [],
    )

    if len(sequence) < 3:

        errors.append(
            "Sequence must contain at least 3 figures."
        )

    # --------------------------------------------------------
    # Rule validation
    # --------------------------------------------------------

    if not question.get(
        "rule_signature"
    ):

        errors.append(
            "Missing rule signature."
        )

    # --------------------------------------------------------
    # Correct answer
    # --------------------------------------------------------

    correct = question.get(
        "correct_answer"
    )

    if not isinstance(
        correct,
        Figure,
    ):

        errors.append(
            "Correct answer is not a Figure object."
        )

    # --------------------------------------------------------
    # Options validation
    # --------------------------------------------------------

    options = question.get(
        "options",
        [],
    )

    if len(options) != 4:

        errors.append(
            "Exactly 4 answer options are required."
        )

    # --------------------------------------------------------
    # Option uniqueness
    # --------------------------------------------------------

    if len(options) == 4:

        signatures = [
            option.signature()
            for option in options
            if isinstance(
                option,
                Figure,
            )
        ]

        if len(signatures) != 4:

            errors.append(
                "Every option must be a Figure."
            )

        elif len(
            set(signatures)
        ) != 4:

            errors.append(
                "Answer options contain duplicates."
            )

    # --------------------------------------------------------
    # Correct answer uniqueness
    # --------------------------------------------------------

    if isinstance(
        correct,
        Figure,
    ):

        correct_signature = (
            correct.signature()
        )

        matching_options = [
            option
            for option in options
            if (
                isinstance(
                    option,
                    Figure,
                )
                and option.signature()
                == correct_signature
            )
        ]

        if len(
            matching_options
        ) != 1:

            errors.append(
                "Correct answer must appear exactly once."
            )

    # --------------------------------------------------------
    # Final result
    # --------------------------------------------------------

    return (
        len(errors) == 0,
        errors,
    )


# ============================================================
# PATTERN SIGNATURES
# ============================================================

def get_pattern_signature(
    question: dict,
) -> tuple:
    """
    Create a structural signature for a Figure Sequence.
    """

    rule_signature = question[
        "rule_signature"
    ]

    sequence_signature = tuple(
        figure.signature()
        for figure in question[
            "sequence"
        ]
    )

    return (
        rule_signature,
        sequence_signature,
    )


def is_unique_pattern(
    question: dict,
    existing_signatures: set,
) -> bool:
    """
    Check whether a generated question introduces
    a new structural pattern.
    """

    signature = get_pattern_signature(
        question
    )

    if signature in existing_signatures:
        return False

    return True


def register_pattern(
    question: dict,
    existing_signatures: set,
) -> None:
    """
    Register a validated pattern.
    """

    signature = get_pattern_signature(
        question
    )

    existing_signatures.add(
        signature
    )


def get_rule_family_signature(
    question: dict,
) -> tuple:
    """
    Create a normalized signature describing
    the underlying transformation pattern.

    Absolute positions are intentionally ignored.
    """

    sequence = question[
        "sequence"
    ]

    if len(sequence) < 2:
        return ()

    movement_pattern = []
    rotation_pattern = []
    colour_pattern = []
    shape_pattern = []
    size_pattern = []
    orientation_pattern = []

    for previous, current in zip(
        sequence,
        sequence[1:],
    ):

        movement_pattern.append(
            (
                current.x - previous.x,
                current.y - previous.y,
            )
        )

        rotation_pattern.append(
            (
                current.rotation
                - previous.rotation
            ) % 360
        )

        colour_pattern.append(
            current.colour
        )

        shape_pattern.append(
            current.shape
        )

        size_pattern.append(
            current.size
        )

        orientation_pattern.append(
            current.orientation
        )

    return (
        tuple(movement_pattern),
        tuple(rotation_pattern),
        tuple(colour_pattern),
        tuple(shape_pattern),
        tuple(size_pattern),
        tuple(orientation_pattern),
    )


def is_similar_pattern(
    question: dict,
    existing_family_signatures: set,
) -> bool:
    """
    Return True if the question belongs to
    an already-used structural pattern family.
    """

    signature = get_rule_family_signature(
        question
    )

    return (
        signature
        in existing_family_signatures
    )


def register_pattern_family(
    question: dict,
    existing_family_signatures: set,
) -> None:
    """
    Register the structural pattern family.
    """

    signature = get_rule_family_signature(
        question
    )

    existing_family_signatures.add(
        signature
    )


# ============================================================
# PATTERN COMPLEXITY / DIFFICULTY
# ============================================================

def calculate_pattern_complexity(
    question: dict,
) -> int:
    """
    Estimate structural complexity.

    Higher score = more interacting transformations.
    """

    sequence = question[
        "sequence"
    ]

    score = 0

    if len(sequence) < 2:
        return score

    # --------------------------------------------------------
    # Position changes
    # --------------------------------------------------------

    movement_changes = {
        (
            current.x - previous.x,
            current.y - previous.y,
        )
        for previous, current in zip(
            sequence,
            sequence[1:],
        )
    }

    if movement_changes != {
        (0, 0)
    }:

        score += 1

    # --------------------------------------------------------
    # Rotation changes
    # --------------------------------------------------------

    rotations = {
        (
            current.rotation
            - previous.rotation
        ) % 360
        for previous, current in zip(
            sequence,
            sequence[1:],
        )
    }

    if rotations != {
        0
    }:

        score += 1

    # --------------------------------------------------------
    # Colour changes
    # --------------------------------------------------------

    colours = {
        figure.colour
        for figure in sequence
    }

    if len(colours) > 1:
        score += 1

    # --------------------------------------------------------
    # Shape changes
    # --------------------------------------------------------

    shapes = {
        figure.shape
        for figure in sequence
    }

    if len(shapes) > 1:
        score += 1

    # --------------------------------------------------------
    # Size changes
    # --------------------------------------------------------

    sizes = {
        figure.size
        for figure in sequence
    }

    if len(sizes) > 1:
        score += 1

    # --------------------------------------------------------
    # Orientation changes
    # --------------------------------------------------------

    orientations = {
        figure.orientation
        for figure in sequence
    }

    if len(orientations) > 1:
        score += 1

    return score


def validate_difficulty(
    question: dict,
) -> tuple[bool, str]:
    """
    Check whether structural complexity matches
    the requested difficulty.
    """

    difficulty = question[
        "difficulty"
    ]

    complexity = calculate_pattern_complexity(
        question
    )

    if difficulty == "easy":

        valid = (
            complexity == 1
        )

    elif difficulty == "medium":

        valid = (
            complexity in (2, 3)
        )

    elif difficulty == "hard":

        valid = (
            complexity >= 4
        )

    else:

        return (
            False,
            "Invalid difficulty.",
        )

    if not valid:

        return (
            False,
            f"Difficulty mismatch: complexity={complexity}",
        )

    return (
        True,
        "Difficulty valid.",
    )


# ============================================================
# PROGRESSIVE MOVEMENT
# ============================================================

def progressive_move(
    figure: Figure,
    dx: int,
    dy: int,
    step_number: int,
    grid_size: int = 5,
) -> Figure:
    """
    Move a figure progressively.

    Example:
        Base direction: dx=1, dy=0

        Step 1 -> move 1
        Step 2 -> move 2
        Step 3 -> move 3
    """

    if step_number < 1:

        raise ValueError(
            "step_number must be at least 1."
        )

    move_x = (
        dx * step_number
    )

    move_y = (
        dy * step_number
    )

    new_x = (
        figure.x + move_x
    )

    new_y = (
        figure.y + move_y
    )

    if not 0 <= new_x < grid_size:

        raise ValueError(
            "Progressive movement leaves the grid."
        )

    if not 0 <= new_y < grid_size:

        raise ValueError(
            "Progressive movement leaves the grid."
        )

    return Figure(
        shape=figure.shape,
        x=new_x,
        y=new_y,
        rotation=figure.rotation,
        size=figure.size,
        colour=figure.colour,
        orientation=figure.orientation,
    )


def alternating_move(
    figure: Figure,
    directions: tuple[
        tuple[int, int],
        ...
    ],
    step_number: int,
    grid_size: int = 5,
) -> Figure:
    """
    Move a figure using a repeating direction pattern.
    """

    if not directions:

        raise ValueError(
            "At least one direction is required."
        )

    direction = directions[
        (step_number - 1)
        % len(directions)
    ]

    dx, dy = direction

    return move(
        figure,
        dx,
        dy,
        grid_size,
    )


# ============================================================
# CYCLE
# ============================================================

@dataclass(frozen=True)
class Cycle:
    """
    Repeating sequence of values.

    Example:
        Cycle(("black", "blue", "green"))

        black → blue → green → black → ...
    """

    values: tuple

    def __post_init__(self):

        if not self.values:

            raise ValueError(
                "Cycle must contain at least one value."
            )

    def get(
        self,
        step_number: int,
    ):
        """
        Return the value for a given step.
        """

        if step_number < 0:

            raise ValueError(
                "step_number cannot be negative."
            )

        return self.values[
            step_number
            % len(self.values)
        ]

    def signature(self) -> tuple:
        """
        Structural identity of this cycle.
        """

        return self.values


def apply_cycle(
    figure: Figure,
    cycle: Cycle,
    step_number: int,
    property_name: str,
) -> Figure:
    """
    Apply a Cycle to one Figure property.
    """

    value = cycle.get(
        step_number
    )

    if property_name == "colour":

        return change_colour(
            figure,
            value,
        )

    if property_name == "shape":

        return change_shape(
            figure,
            value,
        )

    if property_name == "size":

        return change_size(
            figure,
            value,
        )

    if property_name == "orientation":

        return change_orientation(
            figure,
            value,
        )

    raise ValueError(
        f"Unsupported property: {property_name}"
    )


# ============================================================
# RULE SET
# ============================================================

@dataclass(frozen=True)
class RuleSet:
    """
    A collection of deterministic transformations
    applied to a figure in a fixed order.
    """

    movement: tuple[
        int,
        int,
    ] = (0, 0)

    rotation_step: int = 0

    colour_cycle: Cycle | None = None
    shape_cycle: Cycle | None = None
    size_cycle: Cycle | None = None
    orientation_cycle: Cycle | None = None

    boundary_behavior: str = "stop"

    def signature(self) -> tuple:
        """
        Create a structural signature for
        this combination of rules.
        """

        return (
            self.movement,
            self.rotation_step,
            (
                self.colour_cycle.signature()
                if self.colour_cycle
                else None
            ),
            (
                self.shape_cycle.signature()
                if self.shape_cycle
                else None
            ),
            (
                self.size_cycle.signature()
                if self.size_cycle
                else None
            ),
            (
                self.orientation_cycle.signature()
                if self.orientation_cycle
                else None
            ),
            self.boundary_behavior,
        )


def apply_rule_set(
    figure: Figure,
    rules: RuleSet,
    step_number: int,
    grid_size: int = 5,
) -> Figure:
    """
    Apply all active rules in a RuleSet to one figure.
    """

    current = figure

    # --------------------------------------------------------
    # 1. Movement
    # --------------------------------------------------------

    dx, dy = rules.movement

    if dx != 0 or dy != 0:

        if rules.boundary_behavior == "stop":

            current = move(
                current,
                dx,
                dy,
                grid_size,
            )

        else:

            current, _, _ = move_with_boundary(
                current,
                dx,
                dy,
                grid_size,
                rules.boundary_behavior,
            )

    # --------------------------------------------------------
    # 2. Rotation
    # --------------------------------------------------------

    if rules.rotation_step != 0:

        current = rotate(
            current,
            rules.rotation_step,
        )

    # --------------------------------------------------------
    # 3. Colour
    # --------------------------------------------------------

    if rules.colour_cycle:

        current = apply_cycle(
            current,
            rules.colour_cycle,
            step_number,
            "colour",
        )

    # --------------------------------------------------------
    # 4. Shape
    # --------------------------------------------------------

    if rules.shape_cycle:

        current = apply_cycle(
            current,
            rules.shape_cycle,
            step_number,
            "shape",
        )

    # --------------------------------------------------------
    # 5. Size
    # --------------------------------------------------------

    if rules.size_cycle:

        current = apply_cycle(
            current,
            rules.size_cycle,
            step_number,
            "size",
        )

    # --------------------------------------------------------
    # 6. Orientation
    # --------------------------------------------------------

    if rules.orientation_cycle:

        current = apply_cycle(
            current,
            rules.orientation_cycle,
            step_number,
            "orientation",
        )

    return current


def generate_rule_set_sequence(
    start_figure: Figure,
    rules: RuleSet,
    length: int = 5,
    grid_size: int = 5,
) -> list[Figure]:
    """
    Generate a deterministic figure sequence
    using a RuleSet.
    """

    if length < 2:

        raise ValueError(
            "Sequence length must be at least 2."
        )

    sequence = [
        start_figure
    ]

    current = start_figure

    for step in range(
        1,
        length,
    ):

        current = apply_rule_set(
            current,
            rules,
            step,
            grid_size,
        )

        sequence.append(
            current
        )

    return sequence


def get_next_figure_from_rule_set(
    sequence: list[Figure],
    rules: RuleSet,
    grid_size: int = 5,
) -> Figure:
    """
    Calculate the exact next figure from
    a generated sequence.
    """

    if not sequence:

        raise ValueError(
            "Sequence cannot be empty."
        )

    return apply_rule_set(
        figure=sequence[-1],
        rules=rules,
        step_number=len(sequence),
        grid_size=grid_size,
    )


# ============================================================
# DISPLAY PREPARATION
# ============================================================

def prepare_sequence_for_display(
    sequence: list[Figure],
) -> list[dict]:
    """
    Prepare a sequence for the frontend.

    The final figure is intentionally omitted because
    it will be the missing figure.
    """

    if len(sequence) < 2:

        raise ValueError(
            "Sequence must contain at least 2 figures."
        )

    visible_figures = sequence[:-1]

    return [
        {
            "position": index + 1,
            "figure": figure,
        }
        for index, figure
        in enumerate(
            visible_figures
        )
    ]


# ============================================================
# SVG RENDERING
# ============================================================

def figure_to_svg(
    figure: Figure,
    width: int = 120,
    height: int = 120,
) -> str:
    """
    Convert a Figure into an SVG string.

    The figure's x/y grid position is rendered
    visually inside the SVG.
    """

    # --------------------------------------------------------
    # Grid configuration
    # --------------------------------------------------------

    grid_size = 5

    cell_width = (
        width / grid_size
    )

    cell_height = (
        height / grid_size
    )

    # --------------------------------------------------------
    # Calculate visual position
    # --------------------------------------------------------

    cx = (
        figure.x * cell_width
        + cell_width / 2
    )

    cy = (
        figure.y * cell_height
        + cell_height / 2
    )

    # --------------------------------------------------------
    # Calculate figure size
    # --------------------------------------------------------

    base_size = (
        min(
            cell_width,
            cell_height,
        )
        * 0.22
        * figure.size
    )

    # --------------------------------------------------------
    # Rotation
    # --------------------------------------------------------

    transform = (
        f"rotate("
        f"{figure.rotation} "
        f"{cx} "
        f"{cy}"
        f")"
    )

    # --------------------------------------------------------
    # Circle
    # --------------------------------------------------------

    if figure.shape == "circle":

        shape = (
            f'<circle '
            f'cx="{cx}" '
            f'cy="{cy}" '
            f'r="{base_size}" '
            f'fill="{figure.colour}" />'
        )

    # --------------------------------------------------------
    # Square
    # --------------------------------------------------------

    elif figure.shape == "square":

        shape = (
            f'<rect '
            f'x="{cx - base_size}" '
            f'y="{cy - base_size}" '
            f'width="{base_size * 2}" '
            f'height="{base_size * 2}" '
            f'fill="{figure.colour}" />'
        )

    # --------------------------------------------------------
    # Triangle
    # --------------------------------------------------------

    elif figure.shape == "triangle":

        points = (
            f"{cx},{cy - base_size} "
            f"{cx + base_size},{cy + base_size} "
            f"{cx - base_size},{cy + base_size}"
        )

        shape = (
            f'<polygon '
            f'points="{points}" '
            f'fill="{figure.colour}" />'
        )

    # --------------------------------------------------------
    # Diamond
    # --------------------------------------------------------

    elif figure.shape == "diamond":

        points = (
            f"{cx},{cy - base_size} "
            f"{cx + base_size},{cy} "
            f"{cx},{cy + base_size} "
            f"{cx - base_size},{cy}"
        )

        shape = (
            f'<polygon '
            f'points="{points}" '
            f'fill="{figure.colour}" />'
        )

    # --------------------------------------------------------
    # Hexagon
    # --------------------------------------------------------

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

    # --------------------------------------------------------
    # Return SVG
    # --------------------------------------------------------

    return (
        f'<svg '
        f'xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" '
        f'height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'<g transform="{transform}">'
        f'{shape}'
        f'</g>'
        f'</svg>'
    )


def render_sequence(
    sequence: list[Figure],
) -> list[dict]:
    """
    Render every visible figure in a sequence as SVG.

    The final figure is excluded because it represents
    the missing figure.
    """

    visible_figures = sequence[:-1]

    return [
        {
            "position": index + 1,
            "svg": figure_to_svg(
                figure
            ),
        }
        for index, figure
        in enumerate(
            visible_figures
        )
    ]


def render_answer_options(
    options: list[Figure],
) -> list[dict]:
    """
    Convert answer figures into frontend-ready SVG options.

    Exactly four options are required.
    """

    if len(options) != 4:

        raise ValueError(
            "Exactly 4 answer options are required."
        )

    labels = (
        "A",
        "B",
        "C",
        "D",
    )

    return [
        {
            "id": labels[index],
            "svg": figure_to_svg(
                figure
            ),
        }
        for index, figure
        in enumerate(options)
    ]


# ============================================================
# COMPLETE FIGURE QUESTION BUILDER
# ============================================================

def build_complete_figure_question(
    start_figure: Figure,
    rules: RuleSet,
    difficulty: str = "medium",
    sequence_length: int = 5,
) -> dict:
    """
    Build one complete Figure Sequence question.

    Pipeline:

        RuleSet
            ↓
        Sequence
            ↓
        Ground-truth answer
            ↓
        Distractors
            ↓
        SVG rendering
            ↓
        Question object
    """

    if difficulty not in (
        "easy",
        "medium",
        "hard",
    ):

        raise ValueError(
            "Difficulty must be easy, medium, or hard."
        )

    # --------------------------------------------------------
    # Generate the complete sequence.
    # --------------------------------------------------------

    sequence = generate_rule_set_sequence(
        start_figure=start_figure,
        rules=rules,
        length=sequence_length,
    )

    # --------------------------------------------------------
    # Calculate exact next figure.
    # --------------------------------------------------------

    correct_answer = (
        get_next_figure_from_rule_set(
            sequence=sequence,
            rules=rules,
        )
    )

    # --------------------------------------------------------
    # Generate three wrong options.
    # --------------------------------------------------------

    distractor_rule = SequenceRule(
        name="generated",
        dx=rules.movement[0],
        dy=rules.movement[1],
        rotation_step=rules.rotation_step,
        boundary_behavior=rules.boundary_behavior,
    )

    distractors = create_distractors(
        correct=correct_answer,
        rule=distractor_rule,
    )

    # --------------------------------------------------------
    # Combine correct + wrong answers.
    # --------------------------------------------------------

    options = create_answer_options(
        correct_answer=correct_answer,
        distractors=distractors,
    )

    # --------------------------------------------------------
    # Render visible sequence.
    # --------------------------------------------------------

    visible_sequence = render_sequence(
        sequence
    )

    # --------------------------------------------------------
    # Render answer choices.
    # --------------------------------------------------------

    rendered_options = render_answer_options(
        options
    )

    # --------------------------------------------------------
    # Return complete question.
    # --------------------------------------------------------

    return {
        "category": "figure_sequence",
        "difficulty": difficulty,
        "question": "Which figure comes next?",
        "sequence": visible_sequence,
        "options": rendered_options,
        "correct_answer": correct_answer.signature(),
        "rule_signature": rules.signature(),
    }


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    # --------------------------------------------------------
    # Starting figure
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

    # --------------------------------------------------------
    # Rules
    # --------------------------------------------------------

    rules = RuleSet(
        movement=(1, 0),
        rotation_step=90,
        colour_cycle=Cycle(
            (
                "black",
                "blue",
                "green",
            )
        ),
    )

    # --------------------------------------------------------
    # Build question
    #
    # 5x5 grid positions are 0-4.
    # sequence_length=4 means:
    #
    # visible:
    # x=0
    # x=1
    # x=2
    #
    # missing answer:
    # x=3
    # --------------------------------------------------------

    question = build_complete_figure_question(
        start_figure=start,
        rules=rules,
        difficulty="medium",
        sequence_length=4,
    )

    # --------------------------------------------------------
    # Output
    # --------------------------------------------------------

    print(
        "Category:",
        question["category"],
    )

    print(
        "Difficulty:",
        question["difficulty"],
    )

    print(
        "Question:",
        question["question"],
    )

    print("\nSequence:")

    for item in question["sequence"]:

        print(
            item["position"],
            item["svg"],
        )

    print("\nOptions:")

    for option in question["options"]:

        print(
            option["id"],
            option["svg"],
        )

    print("\nCorrect Answer:")

    print(
        question["correct_answer"]
    )

    print("\nRule Signature:")

    print(
        question["rule_signature"]
    )
