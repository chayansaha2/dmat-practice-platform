"""
dMAT Figure Sequence Engine
Core Figure Object
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Figure:
    """
    Represents one figure in a sequence.

    Every property is explicit so the generator
    can later create, compare, validate and render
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
        Used later for duplicate detection.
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


# Supported values for the generator.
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
def move(
    figure: Figure,
    dx: int,
    dy: int,
    grid_size: int = 5
) -> Figure:
    """
    Move a figure by dx, dy inside a square grid.

    Example:
        dx=1, dy=0  -> right
        dx=-1, dy=0 -> left
        dx=0, dy=1  -> down
        dx=0, dy=-1 -> up
    """

    new_x = figure.x + dx
    new_y = figure.y + dy

    if not 0 <= new_x < grid_size:
        raise ValueError("Figure would leave the grid.")

    if not 0 <= new_y < grid_size:
        raise ValueError("Figure would leave the grid.")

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
    degrees: int
) -> Figure:
    """
    Rotate a figure clockwise by the given number of degrees.

    Rotation always stays within 0–359 degrees.
    """

    new_rotation = (figure.rotation + degrees) % 360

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
    colour: str
) -> Figure:
    """
    Change the colour of a figure.

    The new colour must belong to the supported
    colour set.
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
    size: int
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
    orientation: str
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
    shape: str
) -> Figure:
    """
    Change the shape of a figure.

    The new shape must be one of the
    supported shapes.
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
    def move_with_boundary(
    figure: Figure,
    dx: int,
    dy: int,
    grid_size: int = 5,
    behavior: str = "bounce"
) -> tuple[Figure, int, int]:
    """
    Move a figure while applying a boundary rule.

    Returns:
        new_figure, new_dx, new_dy

    Behaviors:
        stop
        bounce
    """

    if behavior not in ("stop", "bounce"):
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

    return new_figure, new_dx, new_dy
    from dataclasses import dataclass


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

        This will later help us prevent the generation
        of repeated patterns.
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
    Apply a sequence rule to a figure.

    step_number starts at 1.
    """

    current = figure

    # 1. Position
    if rule.dx != 0 or rule.dy != 0:
        if rule.boundary_behavior == "stop":
            current = move(
                current,
                rule.dx,
                rule.dy,
                grid_size
            )
        else:
            current, _, _ = move_with_boundary(
                current,
                rule.dx,
                rule.dy,
                grid_size,
                rule.boundary_behavior
            )

    # 2. Rotation
    if rule.rotation_step != 0:
        current = rotate(
            current,
            rule.rotation_step
        )

    # 3. Colour cycle
    if rule.colour_cycle:
        colour = rule.colour_cycle[
            step_number % len(rule.colour_cycle)
        ]
        current = change_colour(
            current,
            colour
        )

    # 4. Shape cycle
    if rule.shape_cycle:
        shape = rule.shape_cycle[
            step_number % len(rule.shape_cycle)
        ]
        current = change_shape(
            current,
            shape
        )

    # 5. Size cycle
    if rule.size_cycle:
        size = rule.size_cycle[
            step_number % len(rule.size_cycle)
        ]
        current = change_size(
            current,
            size
        )

    # 6. Orientation cycle
    if rule.orientation_cycle:
        orientation = rule.orientation_cycle[
            step_number % len(rule.orientation_cycle)
        ]
        current = change_orientation(
            current,
            orientation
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

    The first figure is the starting figure.
    Every following figure is produced by applying
    the same rule.
    """

    if length < 2:
        raise ValueError("Sequence length must be at least 2.")

    sequence = [start_figure]
    current = start_figure

    for step in range(1, length):
        current = apply_rule(
            current,
            rule,
            step,
            grid_size
        )

        sequence.append(current)

    return sequence
    def get_next_figure(
    sequence: list[Figure],
    rule: SequenceRule,
    grid_size: int = 5,
) -> Figure:
    """
    Generate the correct next figure from an existing sequence.
    """

    if not sequence:
        raise ValueError("Sequence cannot be empty.")

    return apply_rule(
        sequence[-1],
        rule,
        len(sequence),
        grid_size
    )
    def create_answer_options(
    correct_answer: Figure,
    distractors: list[Figure],
) -> list[Figure]:
    """
    Create four answer choices:
    one correct answer + three distractors.

    Every option must be structurally different.
    """

    if len(distractors) != 3:
        raise ValueError(
            "Exactly 3 distractors are required."
        )

    options = [correct_answer, *distractors]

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

    Each distractor represents a different plausible
    mistake a student might make when identifying
    the sequence rule.
    """

    distractors = []

    # Distractor 1:
    # Correct position, but rotation is one step behind.
    wrong_rotation = Figure(
        shape=correct.shape,
        x=correct.x,
        y=correct.y,
        rotation=(correct.rotation - rule.rotation_step) % 360,
        size=correct.size,
        colour=correct.colour,
        orientation=correct.orientation,
    )
    distractors.append(wrong_rotation)

    # Distractor 2:
    # Correct rotation, but position is one step behind.
    wrong_position = Figure(
        shape=correct.shape,
        x=correct.x - rule.dx,
        y=correct.y - rule.dy,
        rotation=correct.rotation,
        size=correct.size,
        colour=correct.colour,
        orientation=correct.orientation,
    )

    if wrong_position.x >= 0 and wrong_position.y >= 0:
        distractors.append(wrong_position)

    # Distractor 3:
    # Correct position but different shape.
    alternative_shape = next(
        shape for shape in SHAPES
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

    distractors.append(wrong_shape)

    # Remove accidental duplicates.
    unique = []
    signatures = set()

    for figure in distractors:
        signature = figure.signature()

        if signature != correct.signature() and signature not in signatures:
            unique.append(figure)
            signatures.add(signature)

    if len(unique) != 3:
        raise ValueError(
            "Could not create three unique distractors."
        )

    return unique
    def build_figure_question(
    start_figure: Figure,
    rule: SequenceRule,
    difficulty: str = "medium",
    sequence_length: int = 5,
) -> dict:
    """
    Build one complete Figure Sequence question.

    The final figure is hidden from the student.
    """

    if difficulty not in ("easy", "medium", "hard"):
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
    def validate_figure_question(
    question: dict,
) -> tuple[bool, list[str]]:
    """
    Validate a generated Figure Sequence question.

    Returns:
        (is_valid, errors)
    """

    errors = []

    # -------------------------
    # Basic fields
    # -------------------------

    if question.get("category") != "figure_sequence":
        errors.append("Invalid category.")

    if question.get("difficulty") not in (
        "easy",
        "medium",
        "hard",
    ):
        errors.append("Invalid difficulty.")

    # -------------------------
    # Sequence validation
    # -------------------------

    sequence = question.get("sequence", [])

    if len(sequence) < 3:
        errors.append(
            "Sequence must contain at least 3 figures."
        )

    # -------------------------
    # Rule validation
    # -------------------------

    if not question.get("rule_signature"):
        errors.append(
            "Missing rule signature."
        )

    # -------------------------
    # Correct answer
    # -------------------------

    correct = question.get("correct_answer")

    if not isinstance(correct, Figure):
        errors.append(
            "Correct answer is not a Figure object."
        )

    # -------------------------
    # Options validation
    # -------------------------

    options = question.get("options", [])

    if len(options) != 4:
        errors.append(
            "Exactly 4 answer options are required."
        )

    # -------------------------
    # Option uniqueness
    # -------------------------

    if len(options) == 4:

        signatures = [
            option.signature()
            for option in options
            if isinstance(option, Figure)
        ]

        if len(signatures) != 4:
            errors.append(
                "Every option must be a Figure."
            )

        elif len(set(signatures)) != 4:
            errors.append(
                "Answer options contain duplicates."
            )

    # -------------------------
    # Correct answer uniqueness
    # -------------------------

    if isinstance(correct, Figure):

        correct_signature = correct.signature()

        matching_options = [
            option
            for option in options
            if isinstance(option, Figure)
            and option.signature() == correct_signature
        ]

        if len(matching_options) != 1:
            errors.append(
                "Correct answer must appear exactly once."
            )

    # -------------------------
    # Final result
    # -------------------------

    return (
        len(errors) == 0,
        errors,
    )
