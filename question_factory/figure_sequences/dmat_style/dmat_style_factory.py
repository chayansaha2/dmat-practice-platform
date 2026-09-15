"""
Original dMAT-style Figure Sequence generator.

IMPORTANT:
This generator does NOT copy official dMAT questions or graphics.

It reproduces the documented mechanics:
    - 4 observed matrices
    - predict matrices 5 and 6
    - multiple independent figures
    - movement
    - rotation
    - optional colour/orientation changes
    - horizontal / vertical / diagonal movement
    - bounce behaviour
    - outer-boundary movement
    - x+1 movement
    - x+1 rotation
    - direction cycles

The goal is to generate ORIGINAL questions with the same
reasoning structure, not copies of official items.
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Tuple


GRID = 5

SHAPES = [
    "triangle",
    "arrow",
    "square",
    "circle",
    "diamond",
]

COLOURS = {
    "black": "#111111",
    "blue": "#2563EB",
    "red": "#DC2626",
    "green": "#16A34A",
    "purple": "#7C3AED",
    "orange": "#EA580C",
}

ROTATIONS = [0, 90, 180, 270]


@dataclass(frozen=True)
class Figure:
    x: int
    y: int
    shape: str
    rotation: int = 0
    colour: str = "black"


@dataclass(frozen=True)
class FigureRule:
    kind: str
    dx: int = 0
    dy: int = 0
    step: int = 1
    rotation_step: int = 0
    direction_cycle: Tuple[Tuple[int, int], ...] = ()
    colour_cycle: Tuple[str, ...] = ()


# ---------------------------------------------------------
# Basic geometry
# ---------------------------------------------------------

def clamp(v: int) -> int:
    return max(0, min(GRID - 1, v))


def path_bounce(
    start: int,
    step: int,
    frame: int,
) -> int:
    """
    Bounce between 0 and GRID-1.
    """

    if GRID == 1:
        return 0

    period = 2 * (GRID - 1)

    pos = (start + step * frame) % period

    if pos >= GRID:
        pos = period - pos

    return pos


def diagonal_bounce(
    x: int,
    y: int,
    dx: int,
    dy: int,
    frame: int,
) -> Tuple[int, int]:

    return (
        path_bounce(x, dx, frame),
        path_bounce(y, dy, frame),
    )


# ---------------------------------------------------------
# Boundary paths
# ---------------------------------------------------------

def boundary_cells(clockwise: bool = True):
    cells = []

    # top row
    for x in range(GRID):
        cells.append((x, 0))

    # right column
    for y in range(1, GRID):
        cells.append((GRID - 1, y))

    # bottom row
    for x in range(GRID - 2, -1, -1):
        cells.append((x, GRID - 1))

    # left column
    for y in range(GRID - 2, 0, -1):
        cells.append((0, y))

    if not clockwise:
        cells = list(reversed(cells))

    return cells


def boundary_position(
    start_index: int,
    step: int,
    frame: int,
    clockwise: bool,
) -> Tuple[int, int]:

    cells = boundary_cells(clockwise)

    index = (
        start_index +
        step * frame
    ) % len(cells)

    return cells[index]


# ---------------------------------------------------------
# Rule application
# ---------------------------------------------------------

def apply_rule(
    figure: Figure,
    rule: FigureRule,
    frame: int,
) -> Figure:

    x = figure.x
    y = figure.y

    rotation = figure.rotation
    colour = figure.colour

    if rule.kind == "fixed":
        pass

    elif rule.kind == "horizontal_bounce":
        x = path_bounce(
            figure.x,
            rule.step,
            frame,
        )

    elif rule.kind == "vertical_bounce":
        y = path_bounce(
            figure.y,
            rule.step,
            frame,
        )

    elif rule.kind == "diagonal_bounce":
        x, y = diagonal_bounce(
            figure.x,
            figure.y,
            rule.dx,
            rule.dy,
            frame,
        )

    elif rule.kind == "horizontal_rotation":
        x = path_bounce(
            figure.x,
            rule.step,
            frame,
        )

        rotation = (
            figure.rotation +
            rule.rotation_step * frame
        ) % 360

    elif rule.kind == "vertical_rotation":
        y = path_bounce(
            figure.y,
            rule.step,
            frame,
        )

        rotation = (
            figure.rotation +
            rule.rotation_step * frame
        ) % 360

    elif rule.kind == "boundary_clockwise":
        x, y = boundary_position(
            figure.x,
            rule.step,
            frame,
            True,
        )

    elif rule.kind == "boundary_counterclockwise":
        x, y = boundary_position(
            figure.x,
            rule.step,
            frame,
            False,
        )

    elif rule.kind == "boundary_x_plus_1":
        # 1, 2, 3, 4, 5... boundary cells
        cells = boundary_cells(True)

        distance = frame * (frame + 1) // 2

        index = (
            figure.x +
            distance
        ) % len(cells)

        x, y = cells[index]

    elif rule.kind == "direction_cycle":
        directions = rule.direction_cycle

        dx, dy = directions[
            frame % len(directions)
        ]

        x = clamp(
            figure.x + dx * frame
        )

        y = clamp(
            figure.y + dy * frame
        )

    elif rule.kind == "diagonal_x_plus_1":
        distance = frame * (frame + 1) // 2

        x = path_bounce(
            figure.x,
            rule.dx,
            distance,
        )

        y = path_bounce(
            figure.y,
            rule.dy,
            distance,
        )

    elif rule.kind == "rotation_x_plus_1":
        rotation_steps = (
            frame * (frame + 1) // 2
        )

        rotation = (
            figure.rotation +
            rule.rotation_step *
            rotation_steps
        ) % 360

    elif rule.kind == "colour_cycle":
        cycle = rule.colour_cycle

        colour = cycle[
            frame % len(cycle)
        ]

    return Figure(
        x=x,
        y=y,
        shape=figure.shape,
        rotation=rotation,
        colour=colour,
    )


# ---------------------------------------------------------
# SVG
# ---------------------------------------------------------

def render_figure(
    figure: Figure,
    cell_size: int = 20,
) -> str:

    cx = 10 + figure.x * cell_size
    cy = 10 + figure.y * cell_size

    colour = COLOURS[figure.colour]

    if figure.shape == "circle":

        geometry = (
            f'<circle '
            f'cx="{cx}" cy="{cy}" r="6" '
            f'fill="{colour}"/>'
        )

    elif figure.shape == "square":

        geometry = (
            f'<rect '
            f'x="{cx-6}" y="{cy-6}" '
            f'width="12" height="12" '
            f'fill="{colour}"/>'
        )

    elif figure.shape == "diamond":

        geometry = (
            f'<polygon '
            f'points="{cx},{cy-8} '
            f'{cx+8},{cy} '
            f'{cx},{cy+8} '
            f'{cx-8},{cy}" '
            f'fill="{colour}"/>'
        )

    elif figure.shape == "triangle":

        geometry = (
            f'<polygon '
            f'points="{cx},{cy-8} '
            f'{cx+8},{cy+7} '
            f'{cx-8},{cy+7}" '
            f'fill="{colour}"/>'
        )

    else:
        # arrow
        geometry = (
            f'<polygon '
            f'points="{cx-7},{cy-4} '
            f'{cx+1},{cy-4} '
            f'{cx+1},{cy-8} '
            f'{cx+8},{cy} '
            f'{cx+1},{cy+8} '
            f'{cx+1},{cy+4} '
            f'{cx-7},{cy+4}" '
            f'fill="{colour}"/>'
        )

    if figure.rotation:

        geometry = (
            f'<g transform="rotate('
            f'{figure.rotation} '
            f'{cx} {cy})">'
            f'{geometry}'
            f'</g>'
        )

    return geometry


def render_matrix(
    figures: List[Figure],
) -> str:

    size = 120

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'width="120" height="120" '
        'viewBox="0 0 120 120">',

        '<rect width="120" height="120" '
        'fill="white"/>',

        '<rect x="0" y="0" width="120" height="120" '
        'fill="none" stroke="#CBD5E1" stroke-width="1"/>',
    ]

    # subtle 5x5 grid
    for i in range(1, GRID):
        p = i * 24

        parts.append(
            f'<line x1="{p}" y1="0" '
            f'x2="{p}" y2="120" '
            f'stroke="#E5E7EB" stroke-width="0.7"/>'
        )

        parts.append(
            f'<line x1="0" y1="{p}" '
            f'x2="120" y2="{p}" '
            f'stroke="#E5E7EB" stroke-width="0.7"/>'
        )

    for figure in figures:
        # Coordinates are mapped onto 5x5 cells.
        mapped = Figure(
            x=figure.x,
            y=figure.y,
            shape=figure.shape,
            rotation=figure.rotation,
            colour=figure.colour,
        )

        # renderer uses 24px cells and a 12px center offset
        cx = 12 + mapped.x * 24
        cy = 12 + mapped.y * 24

        colour = COLOURS[mapped.colour]

        if mapped.shape == "circle":

            geometry = (
                f'<circle cx="{cx}" cy="{cy}" r="7" '
                f'fill="{colour}"/>'
            )

        elif mapped.shape == "square":

            geometry = (
                f'<rect x="{cx-7}" y="{cy-7}" '
                f'width="14" height="14" '
                f'rx="1" fill="{colour}"/>'
            )

        elif mapped.shape == "diamond":

            geometry = (
                f'<polygon points="'
                f'{cx},{cy-9} '
                f'{cx+9},{cy} '
                f'{cx},{cy+9} '
                f'{cx-9},{cy}" '
                f'fill="{colour}"/>'
            )

        elif mapped.shape == "triangle":

            geometry = (
                f'<polygon points="'
                f'{cx},{cy-9} '
                f'{cx+9},{cy+8} '
                f'{cx-9},{cy+8}" '
                f'fill="{colour}"/>'
            )

        else:

            geometry = (
                f'<polygon points="'
                f'{cx-8},{cy-4} '
                f'{cx+1},{cy-4} '
                f'{cx+1},{cy-9} '
                f'{cx+10},{cy} '
                f'{cx+1},{cy+9} '
                f'{cx+1},{cy+4} '
                f'{cx-8},{cy+4}" '
                f'fill="{colour}"/>'
            )

        if mapped.rotation:

            geometry = (
                f'<g transform="rotate('
                f'{mapped.rotation} '
                f'{cx} {cy})">'
                f'{geometry}'
                f'</g>'
            )

        parts.append(geometry)

    parts.append("</svg>")

    return "".join(parts)


# ---------------------------------------------------------
# Rule library
# ---------------------------------------------------------

def easy_rules():

    return [
        FigureRule(
            kind="horizontal_bounce",
            step=1,
        ),

        FigureRule(
            kind="vertical_bounce",
            step=1,
        ),

        FigureRule(
            kind="diagonal_bounce",
            dx=1,
            dy=1,
        ),

        FigureRule(
            kind="boundary_clockwise",
            step=1,
        ),

        FigureRule(
            kind="boundary_counterclockwise",
            step=1,
        ),
    ]


def medium_rules():

    return [
        FigureRule(
            kind="horizontal_rotation",
            step=1,
            rotation_step=90,
        ),

        FigureRule(
            kind="vertical_rotation",
            step=1,
            rotation_step=90,
        ),

        FigureRule(
            kind="boundary_clockwise",
            step=2,
        ),

        FigureRule(
            kind="direction_cycle",
            direction_cycle=(
                (-1, 0),
                (0, -1),
                (1, 0),
                (0, 1),
            ),
        ),

        FigureRule(
            kind="diagonal_bounce",
            dx=1,
            dy=-1,
        ),

        FigureRule(
            kind="colour_cycle",
            colour_cycle=(
                "black",
                "red",
                "black",
                "red",
            ),
        ),
    ]


def hard_rules():

    return [
        FigureRule(
            kind="boundary_x_plus_1",
        ),

        FigureRule(
            kind="diagonal_x_plus_1",
            dx=1,
            dy=1,
        ),

        FigureRule(
            kind="rotation_x_plus_1",
            rotation_step=90,
        ),

        FigureRule(
            kind="direction_cycle",
            direction_cycle=(
                (0, 1),
                (1, 0),
                (0, -1),
                (-1, 0),
            ),
        ),

        FigureRule(
            kind="horizontal_rotation",
            step=1,
            rotation_step=90,
        ),

        FigureRule(
            kind="vertical_rotation",
            step=1,
            rotation_step=-90,
        ),
    ]


# ---------------------------------------------------------
# Figure generation
# ---------------------------------------------------------

def choose_non_overlapping_positions(
    rng: random.Random,
    count: int,
) -> List[Tuple[int, int]]:

    cells = [
        (x, y)
        for y in range(GRID)
        for x in range(GRID)
    ]

    rng.shuffle(cells)

    return cells[:count]


def create_base_figures(
    rng: random.Random,
    count: int,
) -> List[Figure]:

    positions = choose_non_overlapping_positions(
        rng,
        count,
    )

    figures = []

    for x, y in positions:

        figures.append(
            Figure(
                x=x,
                y=y,
                shape=rng.choice(SHAPES),
                rotation=rng.choice(ROTATIONS),
                colour="black",
            )
        )

    return figures


def generate_frames(
    base_figures: List[Figure],
    rules: List[FigureRule],
) -> List[List[Figure]]:

    """
    Generate six sequential matrices.

    Frames 0-3:
        observed matrices

    Frames 4-5:
        future matrices that the candidate must predict
    """

    frames = []

    # Six frames = 4 observed + 2 future.
    for frame in range(6):

        current = []

        for figure, rule in zip(
            base_figures,
            rules,
        ):

            current.append(
                apply_rule(
                    figure,
                    rule,
                    frame,
                )
            )

        frames.append(current)

    return frames


# ---------------------------------------------------------
# Validation
# ---------------------------------------------------------

def positions_are_valid(
    figures: List[Figure],
) -> bool:

    positions = [
        (f.x, f.y)
        for f in figures
    ]

    return (
        len(positions) ==
        len(set(positions))
    )


def frame_sequence_valid(
    frames: List[List[Figure]],
) -> bool:

    for frame in frames:

        if not positions_are_valid(frame):
            return False

        for figure in frame:

            if not (
                0 <= figure.x < GRID
                and
                0 <= figure.y < GRID
            ):
                return False

    return True


def question_signature(
    frames: List[List[Figure]],
) -> Tuple:

    return tuple(
        tuple(
            (
                f.x,
                f.y,
                f.shape,
                f.rotation,
                f.colour,
            )
            for f in frame
        )
        for frame in frames
    )


# ---------------------------------------------------------
# Answer options
# ---------------------------------------------------------

def mutate_frame(
    frame: List[Figure],
    mutation: str,
    rng: random.Random,
) -> List[Figure]:

    result = list(frame)

    index = rng.randrange(len(result))
    target = result[index]

    if mutation == "position":

        choices = [
            (x, y)
            for y in range(GRID)
            for x in range(GRID)
            if (x, y) != (target.x, target.y)
            and
            (x, y) not in [
                (f.x, f.y)
                for j, f in enumerate(result)
                if j != index
            ]
        ]

        if choices:

            x, y = rng.choice(choices)

            result[index] = Figure(
                x=x,
                y=y,
                shape=target.shape,
                rotation=target.rotation,
                colour=target.colour,
            )

    elif mutation == "rotation":

        result[index] = Figure(
            x=target.x,
            y=target.y,
            shape=target.shape,
            rotation=(target.rotation + 90) % 360,
            colour=target.colour,
        )

    elif mutation == "shape":

        choices = [
            shape
            for shape in SHAPES
            if shape != target.shape
        ]

        result[index] = Figure(
            x=target.x,
            y=target.y,
            shape=rng.choice(choices),
            rotation=target.rotation,
            colour=target.colour,
        )

    return result


def build_answer_options(
    correct5: List[Figure],
    correct6: List[Figure],
    rng: random.Random,
):

    mutations = [
        ("position", "position"),
        ("rotation", "position"),
        ("shape", "rotation"),
        ("rotation", "shape"),
        ("position", "shape"),
    ]

    candidates = []

    for mutation5, mutation6 in mutations:

        candidate5 = mutate_frame(
            correct5,
            mutation5,
            rng,
        )

        candidate6 = mutate_frame(
            correct6,
            mutation6,
            rng,
        )

        candidates.append(
            (candidate5, candidate6)
        )

    # Six choices total: correct + five distractors.
    correct = (
        correct5,
        correct6,
    )

    choices = [correct]

    for candidate in candidates:

        if candidate not in choices:

            choices.append(candidate)

    # Remove accidental duplicate choices structurally.
    unique = []

    seen = set()

    for pair in choices:

        signature = (
            question_signature([pair[0]]),
            question_signature([pair[1]]),
        )

        if signature not in seen:

            seen.add(signature)
            unique.append(pair)

    # Exactly six answer pairs are required.
    while len(unique) < 6:

        mutation5 = rng.choice(
            ["position", "rotation", "shape"]
        )

        mutation6 = rng.choice(
            ["position", "rotation", "shape"]
        )

        candidate = (
            mutate_frame(
                correct5,
                mutation5,
                rng,
            ),
            mutate_frame(
                correct6,
                mutation6,
                rng,
            ),
        )

        signature = (
            question_signature([candidate[0]]),
            question_signature([candidate[1]]),
        )

        if signature not in seen:

            seen.add(signature)
            unique.append(candidate)

    rng.shuffle(unique)

    correct_index = unique.index(correct)

    return unique, correct_index


# ---------------------------------------------------------
# Main generator
# ---------------------------------------------------------



def generate_question(seed: int, difficulty: str) -> dict:
    """
    Robust dMAT-style Figure Sequence generator.

    Format:
        4 observed matrices
        2 future matrices
        4 answer choices

    The generator searches for a collision-free rule combination
    instead of relying on a fixed fallback.
    """

    rng = random.Random(seed)

    # ---------------------------------------------------------
    # Difficulty configuration
    # ---------------------------------------------------------

    if difficulty == "easy":
        figure_count_choices = [2]
        pool = easy_rules()

    elif difficulty == "medium":
        figure_count_choices = [2, 3]
        pool = medium_rules()

    elif difficulty == "hard":
        figure_count_choices = [3, 4]
        pool = hard_rules()

    else:
        raise ValueError(
            f"Unknown difficulty: {difficulty}"
        )

    # Remove duplicate rule kinds.
    rule_map = {}

    for rule in pool:
        rule_map[rule.kind] = rule

    available_rules = list(rule_map.values())

    # ---------------------------------------------------------
    # Search for a valid sequence.
    # ---------------------------------------------------------

    for attempt in range(5000):

        local_rng = random.Random(
            seed + attempt * 100003
        )

        figure_count = local_rng.choice(
            figure_count_choices
        )

        if len(available_rules) >= figure_count:
            selected_rules = local_rng.sample(
                available_rules,
                figure_count,
            )
        else:
            selected_rules = [
                local_rng.choice(available_rules)
                for _ in range(figure_count)
            ]

        # -----------------------------------------------------
        # Random separated starting positions.
        # -----------------------------------------------------

        cells = [
            (x, y)
            for y in range(GRID)
            for x in range(GRID)
        ]

        local_rng.shuffle(cells)

        chosen_cells = []

        for cell in cells:

            if all(
                abs(cell[0] - other[0]) +
                abs(cell[1] - other[1]) >= 2
                for other in chosen_cells
            ):
                chosen_cells.append(cell)

            if len(chosen_cells) == figure_count:
                break

        if len(chosen_cells) != figure_count:
            continue

        shapes = [
            "triangle",
            "square",
            "circle",
            "diamond",
        ]

        local_rng.shuffle(shapes)

        base_figures = []

        for i, (x, y) in enumerate(chosen_cells):

            base_figures.append(
                Figure(
                    x=x,
                    y=y,
                    shape=shapes[i % len(shapes)],
                    rotation=local_rng.choice(
                        [0, 90, 180, 270]
                    ),
                    colour="black",
                )
            )

        # -----------------------------------------------------
        # Generate all six matrices.
        # -----------------------------------------------------

        try:
            frames = generate_frames(
                base_figures,
                selected_rules,
            )
        except Exception:
            continue

        if len(frames) != 6:
            continue

        # Every matrix must contain unique positions.
        if not all(
            positions_are_valid(frame)
            for frame in frames
        ):
            continue

        # Entire sequence must be valid.
        if not frame_sequence_valid(frames):
            continue

        # -----------------------------------------------------
        # Reject trivial sequences.
        # -----------------------------------------------------

        frame_signatures = []

        for frame in frames:

            frame_signatures.append(
                tuple(
                    (
                        f.x,
                        f.y,
                        f.shape,
                        f.rotation,
                    )
                    for f in frame
                )
            )

        # Need meaningful temporal change.
        if len(set(frame_signatures)) < 4:
            continue

        # Every figure should participate in some change.
        useful_figures = 0

        for figure_index in range(figure_count):

            trajectory = [
                (
                    frame[figure_index].x,
                    frame[figure_index].y,
                    frame[figure_index].rotation,
                    frame[figure_index].shape,
                )
                for frame in frames
            ]

            if len(set(trajectory)) > 1:
                useful_figures += 1

        if useful_figures == 0:
            continue

        # -----------------------------------------------------
        # Correct future pair.
        # -----------------------------------------------------

        correct5 = frames[4]
        correct6 = frames[5]

        def clone_pair():

            return (
                [
                    Figure(
                        x=f.x,
                        y=f.y,
                        shape=f.shape,
                        rotation=f.rotation,
                        colour=f.colour,
                    )
                    for f in correct5
                ],
                [
                    Figure(
                        x=f.x,
                        y=f.y,
                        shape=f.shape,
                        rotation=f.rotation,
                        colour=f.colour,
                    )
                    for f in correct6
                ],
            )

        # -----------------------------------------------------
        # Create plausible distractors.
        # -----------------------------------------------------

        candidates = []

        candidates.append(
            clone_pair()
        )

        mutation_types = [
            "move5",
            "move6",
            "rotate5",
            "rotate6",
            "shape5",
            "shape6",
            "reverse5",
            "reverse6",
        ]

        local_rng.shuffle(mutation_types)

        for mutation in mutation_types:

            pair = clone_pair()

            matrix_index = (
                0 if mutation.endswith("5")
                else 1
            )

            figures = pair[matrix_index]

            if not figures:
                continue

            target_index = local_rng.randrange(
                len(figures)
            )

            target = figures[target_index]

            if mutation.startswith("move"):

                directions = [
                    (1, 0),
                    (-1, 0),
                    (0, 1),
                    (0, -1),
                ]

                dx, dy = local_rng.choice(
                    directions
                )

                replacement = Figure(
                    x=max(
                        0,
                        min(GRID - 1, target.x + dx)
                    ),
                    y=max(
                        0,
                        min(GRID - 1, target.y + dy)
                    ),
                    shape=target.shape,
                    rotation=target.rotation,
                    colour=target.colour,
                )

            elif mutation.startswith("rotate"):

                replacement = Figure(
                    x=target.x,
                    y=target.y,
                    shape=target.shape,
                    rotation=(
                        target.rotation + 90
                    ) % 360,
                    colour=target.colour,
                )

            elif mutation.startswith("shape"):

                shape_options = [
                    "triangle",
                    "square",
                    "circle",
                    "diamond",
                ]

                alternatives = [
                    x for x in shape_options
                    if x != target.shape
                ]

                replacement = Figure(
                    x=target.x,
                    y=target.y,
                    shape=local_rng.choice(
                        alternatives
                    ),
                    rotation=target.rotation,
                    colour=target.colour,
                )

            else:

                # Plausible reversal:
                # move the figure one step opposite
                # to its predicted direction.
                replacement = Figure(
                    x=max(
                        0,
                        min(
                            GRID - 1,
                            target.x - 1
                        )
                    ),
                    y=target.y,
                    shape=target.shape,
                    rotation=target.rotation,
                    colour=target.colour,
                )

            figures[target_index] = replacement

            if frame_sequence_valid(pair):

                candidates.append(pair)

        # -----------------------------------------------------
        # Remove duplicate answer pairs.
        # -----------------------------------------------------

        unique = []
        seen = set()

        for pair in candidates:

            key = json.dumps(
                [
                    [
                        asdict(f)
                        for f in pair[0]
                    ],
                    [
                        asdict(f)
                        for f in pair[1]
                    ],
                ],
                sort_keys=True,
            )

            if key not in seen:

                seen.add(key)
                unique.append(pair)

        if len(unique) < 4:
            continue

        # -----------------------------------------------------
        # Put correct answer at a deterministic random position.
        # -----------------------------------------------------

        correct_key = json.dumps(
            [
                [
                    asdict(f)
                    for f in correct5
                ],
                [
                    asdict(f)
                    for f in correct6
                ],
            ],
            sort_keys=True,
        )

        # -----------------------------------------------------
        # Guarantee that the correct pair is among the four
        # displayed choices.
        # -----------------------------------------------------

        correct_pair = None
        distractors = []

        for pair in unique:

            key = json.dumps(
                [
                    [
                        asdict(f)
                        for f in pair[0]
                    ],
                    [
                        asdict(f)
                        for f in pair[1]
                    ],
                ],
                sort_keys=True,
            )

            if key == correct_key:
                correct_pair = pair
            else:
                distractors.append(pair)

        if correct_pair is None:
            continue

        if len(distractors) < 3:
            continue

        # Randomly select exactly three distractors.
        selected_distractors = local_rng.sample(
            distractors,
            3,
        )

        # Put the correct pair at a random A-D position.
        choices = selected_distractors + [
            correct_pair
        ]

        local_rng.shuffle(choices)

        correct_index = next(
            i
            for i, pair in enumerate(choices)
            if json.dumps(
                [
                    [
                        asdict(f)
                        for f in pair[0]
                    ],
                    [
                        asdict(f)
                        for f in pair[1]
                    ],
                ],
                sort_keys=True,
            ) == correct_key
        )

        # -----------------------------------------------------
        # Render exactly four choices.
        # -----------------------------------------------------

        option_data = []

        for pair in choices:

            option_data.append(
                {
                    "matrix_5": render_matrix(
                        pair[0]
                    ),
                    "matrix_6": render_matrix(
                        pair[1]
                    ),
                }
            )

        # -----------------------------------------------------
        # Verify rendered options are unique.
        # -----------------------------------------------------

        rendered_keys = [
            (
                option["matrix_5"],
                option["matrix_6"],
            )
            for option in option_data
        ]

        if len(rendered_keys) != len(
            set(rendered_keys)
        ):
            continue

        # -----------------------------------------------------
        # Fingerprint.
        # -----------------------------------------------------

        fingerprint_source = json.dumps(
            {
                "observed": [
                    [
                        asdict(f)
                        for f in frame
                    ]
                    for frame in frames[:4]
                ],
                "options": option_data,
                "rules": [
                    rule.kind
                    for rule in selected_rules
                ],
            },
            sort_keys=True,
        )

        fingerprint = hashlib.sha256(
            fingerprint_source.encode()
        ).hexdigest()

        return {
            "category": "figure_sequence",

            "difficulty": difficulty,

            "question_text": (
                "Study the four matrices and determine "
                "which pair represents the next two "
                "matrices in the sequence."
            ),

            "matrix_size": "5x5",

            "observed_matrices": [
                render_matrix(frame)
                for frame in frames[:4]
            ],

            "future_matrices": [
                render_matrix(frame)
                for frame in frames[4:6]
            ],

            "sequence_figures": [
                [
                    asdict(f)
                    for f in frame
                ]
                for frame in frames
            ],

            "options": {
                chr(ord("A") + i): option_data[i]
                for i in range(4)
            },

            "correct_answer": chr(
                ord("A") + correct_index
            ),

            "rules": [
                asdict(rule)
                for rule in selected_rules
            ],

            "figure_count": figure_count,

            "fingerprint": fingerprint,

            "validation_status": "pending",

            "source_type": "original",
        }

    raise RuntimeError(
        f"Could not generate a valid {difficulty} "
        f"dMAT-style question after 5000 attempts."
    )


# ---------------------------------------------------------
# CLI preview
# ---------------------------------------------------------

if __name__ == "__main__":

    for difficulty in [
        "easy",
        "medium",
        "hard",
    ]:

        q = generate_question(
            seed=2026091500 +
            ["easy", "medium", "hard"].index(
                difficulty
            ),
            difficulty=difficulty,
        )

        print()
        print("=" * 80)
        print("DIFFICULTY:", difficulty)
        print("FIGURES:", q["figure_count"])
        print("ANSWER:", q["correct_answer"])
        print("OPTIONS:", list(q["options"].keys()))
        print("FINGERPRINT:", q["fingerprint"][:20])

        print()
        print("RULES:")

        for i, rule in enumerate(
            q["rules"],
            start=1,
        ):

            print(
                f"  Figure {i}: "
                f"{rule['kind']}"
            )

        print()
        print(
            "Observed matrices:",
            len(q["observed_matrices"]),
        )

        print(
            "Answer pairs:",
            len(q["options"]),
        )
