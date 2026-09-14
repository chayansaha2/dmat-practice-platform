from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple, Dict, Any
import random

from generator import (
    Figure,
    RuleSet,
    GRID_SIZE,
    SHAPES,
    COLOURS,
    ORIENTATIONS,
    ROTATIONS,
)

try:
    from attribute_controller import AttributeDiversityController
except ImportError:
    from .attribute_controller import AttributeDiversityController


# ============================================================
# PATTERN DEFINITION
# ============================================================

@dataclass(frozen=True)
class PatternDefinition:
    """
    Describes one figure-sequence pattern configuration.

    This is NOT the final question.

    It tells the generator:
        - what the starting figure is
        - what rules should be applied
        - what family the pattern belongs to
        - what difficulty it represents
    """

    family: str
    difficulty: str
    start_figure: Figure
    rules: RuleSet
    sequence_length: int = 4

    def signature(self) -> Tuple[Any, ...]:
        return (
            self.family,
            self.difficulty,
            self.start_figure.signature(),
            self.rules.signature(),
            self.sequence_length,
        )


# ============================================================
# FACTORY
# ============================================================

class PatternFactory:
    """
    Creates varied figure-sequence pattern definitions.

    The factory deliberately separates:

        PATTERN DESIGN
              ↓
        QUESTION GENERATION
              ↓
        VALIDATION
              ↓
        STORAGE

    This allows us to create thousands of combinations later.
    """

    def __init__(
        self,
        seed: Optional[int] = None,
        attribute_controller: Optional[AttributeDiversityController] = None,
    ):

        self.random = random.Random(seed)

        # Attribute diversity is a preference layer only.
        # Pattern-specific rules still control the actual sequence.
        self.attribute_controller = (
            attribute_controller
            if attribute_controller is not None
            else AttributeDiversityController(seed=seed)
        )

    # ========================================================
    # RANDOM BASIC VALUES
    # ========================================================

    def random_shape(self) -> str:
        # Prefer an underrepresented shape.
        return self.attribute_controller.choose_shape()

    def random_colour(self) -> str:
        # Prefer an underrepresented colour.
        return self.attribute_controller.choose_colour()

    def random_orientation(self) -> str:
        # Prefer an underrepresented orientation.
        return self.attribute_controller.choose_orientation()

    def random_rotation(self) -> int:
        # Prefer an underrepresented rotation.
        return self.attribute_controller.choose_rotation()

    def random_position(
        self,
        positions: Optional[list[Tuple[int, int]]] = None,
    ) -> Tuple[int, int]:
        # Position diversity is applied only within valid positions.
        if positions is None:
            positions = [
                (x, y)
                for x in range(GRID_SIZE)
                for y in range(GRID_SIZE)
            ]

        return self.attribute_controller.choose_position(positions)

    # ========================================================
    # START FIGURE
    # ========================================================

    def create_start_figure(
        self,
        x: Optional[int] = None,
        y: Optional[int] = None,
    ) -> Figure:

        if x is None and y is None:
            x, y = self.random_position()
        else:
            x = (
                self.random.randint(0, GRID_SIZE - 1)
                if x is None
                else x
            )
            y = (
                self.random.randint(0, GRID_SIZE - 1)
                if y is None
                else y
            )

        return Figure(
            shape=self.random_shape(),
            x=x,
            y=y,
            rotation=self.random_rotation(),
            size=self.random.randint(1, 2),
            colour=self.random_colour(),
            orientation=self.random_orientation(),
        )

    # ========================================================
    # SAFE START POSITION
    # ========================================================

    def safe_start_for_movement(
        self,
        movement: Tuple[int, int],
        sequence_length: int = 4,
    ) -> Tuple[int, int]:

        dx, dy = movement

        required_steps = sequence_length

        # ----------------------------------------------------
        # Horizontal movement
        # ----------------------------------------------------

        if dx > 0:

            max_x = GRID_SIZE - 1 - required_steps

            if max_x < 0:
                max_x = 0

            x = self.random.randint(
                0,
                max_x,
            )

        elif dx < 0:

            min_x = required_steps

            if min_x >= GRID_SIZE:
                min_x = GRID_SIZE - 1

            x = self.random.randint(
                min_x,
                GRID_SIZE - 1,
            )

        else:

            x = self.random.randint(
                0,
                GRID_SIZE - 1,
            )

        # ----------------------------------------------------
        # Vertical movement
        # ----------------------------------------------------

        if dy > 0:

            max_y = GRID_SIZE - 1 - required_steps

            if max_y < 0:
                max_y = 0

            y = self.random.randint(
                0,
                max_y,
            )

        elif dy < 0:

            min_y = required_steps

            if min_y >= GRID_SIZE:
                min_y = GRID_SIZE - 1

            y = self.random.randint(
                min_y,
                GRID_SIZE - 1,
            )

        else:

            y = self.random.randint(
                0,
                GRID_SIZE - 1,
            )

        return x, y

    # ========================================================
    # ATTRIBUTE-AWARE CYCLE SELECTION
    # ========================================================

    def _choose_cycle(
        self,
        cycles,
        counter,
    ):
        """
        Prefer a cycle whose values are collectively underrepresented.

        This does not change the rule itself. It only balances which
        already-valid cycle definition is selected.
        """

        if not cycles:
            raise ValueError("Cycle collection cannot be empty.")

        scored = []

        for cycle in cycles:
            values = list(cycle)

            if not values:
                scored.append(1.0)
                continue

            average_count = sum(
                counter.get(value, 0)
                for value in values
            ) / len(values)

            # Lower usage -> higher weight.
            weight = 1.0 / (1.0 + average_count)

            # Keep a small amount of randomness.
            weight += 0.05

            scored.append(weight)

        return self.random.choices(
            list(cycles),
            weights=scored,
            k=1,
        )[0]

    def _record_pattern_start(self, pattern: PatternDefinition) -> None:
        """
        Record starting attributes after a pattern is created.

        The factory defines patterns, while the question generator
        produces the complete sequence. Therefore we intentionally
        record only the starting figure here.
        """

        figure = pattern.start_figure

        self.attribute_controller.record(
            shape=figure.shape,
            colour=figure.colour,
            rotation=figure.rotation,
            orientation=figure.orientation,
            position=(figure.x, figure.y),
        )

    # ========================================================
    # CREATE PATTERN
    # ========================================================

    def create_pattern(
        self,
        family: str,
        difficulty: str,
    ) -> PatternDefinition:

        method_name = f"create_{family}"

        method = getattr(
            self,
            method_name,
            None,
        )

        if method is None:

            raise ValueError(
                f"Unknown pattern family: {family}"
            )

        pattern = method(
            difficulty
        )

        self._record_pattern_start(pattern)

        return pattern

    # ========================================================
    # EASY PATTERNS
    # ========================================================

    def create_horizontal_movement(
        self,
        difficulty: str = "easy",
    ) -> PatternDefinition:

        movement = self.random.choice([
            (1, 0),
            (-1, 0),
        ])

        sequence_length = 4

        x, y = self.safe_start_for_movement(
            movement,
            sequence_length,
        )

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
            boundary="stop",
        )

        return PatternDefinition(
            family="horizontal_movement",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=sequence_length,
        )

    # --------------------------------------------------------

    def create_vertical_movement(
        self,
        difficulty: str = "easy",
    ) -> PatternDefinition:

        movement = self.random.choice([
            (0, 1),
            (0, -1),
        ])

        sequence_length = 4

        x, y = self.safe_start_for_movement(
            movement,
            sequence_length,
        )

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
            boundary="stop",
        )

        return PatternDefinition(
            family="vertical_movement",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=sequence_length,
        )

    # --------------------------------------------------------

    def create_diagonal_movement(
        self,
        difficulty: str = "easy",
    ) -> PatternDefinition:

        movement = self.random.choice([
            (1, 1),
            (1, -1),
            (-1, 1),
            (-1, -1),
        ])

        sequence_length = 3

        x, y = self.safe_start_for_movement(
            movement,
            sequence_length,
        )

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
            boundary="stop",
        )

        return PatternDefinition(
            family="diagonal_movement",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=sequence_length,
        )

    # --------------------------------------------------------

    def create_rotation(
        self,
        difficulty: str = "easy",
    ) -> PatternDefinition:

        """
        Create a pure rotation pattern.

        The generator's validator accepts the standard 90-degree
        rotation states. We therefore use 90/-90 degree steps and
        start at rotation 0.

        The sequence length is 3:
            0° → 90° → 180° → answer 270°
        or:
            0° → 270° → 180° → answer 90°

        Thus the answer cannot repeat a visible rotation state.
        A triangle is used so the rotation is visually meaningful.
        """

        rotation_step = self.random.choice([
            90,
            -90,
        ])

        base = self.create_start_figure()

        # Force a rotation-sensitive shape and a canonical starting
        # rotation so every intermediate rotation remains compatible
        # with the validator's supported rotation states.
        start = type(base)(
            shape="triangle",
            x=base.x,
            y=base.y,
            rotation=self.random.choice([0, 90, 180, 270]),
            size=base.size,
            colour=base.colour,
            orientation=base.orientation,
        )

        rules = RuleSet(
            rotation_step=rotation_step,
        )

        return PatternDefinition(
            family="rotation",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=3,
        )

    # --------------------------------------------------------

    def create_colour_cycle(
        self,
        difficulty: str = "easy",
    ) -> PatternDefinition:

        """
        Create a pure colour-cycle pattern.

        The question generator creates sequence_length + 1 figures:
        four visible figures plus the missing answer. Therefore the
        colour cycle must contain at least five distinct states.

        The starting colour is explicitly set to cycle[0], followed
        by cycle[1], cycle[2], cycle[3], cycle[4]. This guarantees
        that the answer cannot repeat a visible colour state.
        """

        cycles = [
            (
                "black",
                "blue",
                "green",
                "red",
                "orange",
            ),
            (
                "red",
                "orange",
                "purple",
                "black",
                "blue",
            ),
            (
                "blue",
                "green",
                "red",
                "orange",
                "purple",
            ),
            (
                "purple",
                "black",
                "orange",
                "blue",
                "green",
            ),
            (
                "orange",
                "purple",
                "blue",
                "green",
                "red",
            ),
        ]

        colour_cycle = self._choose_cycle(
            cycles,
            self.attribute_controller.colour_counts,
        )

        base = self.create_start_figure(
            x=self.random.randint(
                0,
                GRID_SIZE - 1,
            ),
            y=self.random.randint(
                0,
                GRID_SIZE - 1,
            ),
        )

        # Align the initial figure with cycle[0].
        start = type(base)(
            shape=base.shape,
            x=base.x,
            y=base.y,
            rotation=base.rotation,
            size=base.size,
            colour=colour_cycle[0],
            orientation=base.orientation,
        )

        rules = RuleSet(
            colour_cycle=colour_cycle,
        )

        return PatternDefinition(
            family="colour_cycle",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=4,
        )

    # --------------------------------------------------------

    def create_shape_cycle(
        self,
        difficulty: str = "easy",
    ) -> PatternDefinition:

        """
        Create a pure shape-cycle pattern.

        The question generator creates sequence_length + 1 figures:
        four visible figures plus the missing answer.

        Therefore the cycle must contain five distinct shapes.
        The start figure is aligned with cycle[0] so the sequence is:

            shape[0] -> shape[1] -> shape[2] -> shape[3] -> shape[4]

        This prevents the correct answer from repeating a visible figure.
        """

        cycles = [
            (
                "circle",
                "square",
                "triangle",
                "diamond",
                "hexagon",
            ),
            (
                "square",
                "triangle",
                "diamond",
                "hexagon",
                "circle",
            ),
            (
                "triangle",
                "diamond",
                "hexagon",
                "circle",
                "square",
            ),
            (
                "diamond",
                "hexagon",
                "circle",
                "square",
                "triangle",
            ),
            (
                "hexagon",
                "circle",
                "square",
                "triangle",
                "diamond",
            ),
        ]

        shape_cycle = self._choose_cycle(
            cycles,
            self.attribute_controller.shape_counts,
        )

        base = self.create_start_figure(
            x=self.random.randint(
                0,
                GRID_SIZE - 1,
            ),
            y=self.random.randint(
                0,
                GRID_SIZE - 1,
            ),
        )

        # Align the initial figure with cycle[0].
        start = type(base)(
            shape=shape_cycle[0],
            x=base.x,
            y=base.y,
            rotation=base.rotation,
            size=base.size,
            colour=base.colour,
            orientation=base.orientation,
        )

        rules = RuleSet(
            shape_cycle=shape_cycle,
        )

        return PatternDefinition(
            family="shape_cycle",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=4,
        )

    # --------------------------------------------------------

    def create_orientation_cycle(
        self,
        difficulty: str = "easy",
    ) -> PatternDefinition:

        """
        Create a pure orientation-cycle pattern with five distinct
        visible states plus the missing answer.

        Five orientation states are selected from the generator's
        eight-direction orientation vocabulary. This keeps the rule
        purely about orientation while avoiding repeated complete
        figures in the standard 4-visible + 1-answer format.
        """

        cycles = [
            (
                "horizontal",
                "diagonal_down",
                "vertical",
                "diagonal_up",
                "horizontal_reverse",
            ),
            (
                "vertical",
                "diagonal_up",
                "horizontal_reverse",
                "diagonal_up_reverse",
                "vertical_reverse",
            ),
            (
                "diagonal_down",
                "vertical",
                "diagonal_up",
                "horizontal_reverse",
                "diagonal_up_reverse",
            ),
            (
                "diagonal_up",
                "horizontal_reverse",
                "diagonal_up_reverse",
                "vertical_reverse",
                "diagonal_down_reverse",
            ),
            (
                "horizontal_reverse",
                "diagonal_up_reverse",
                "vertical_reverse",
                "diagonal_down_reverse",
                "horizontal",
            ),
        ]

        orientation_cycle = self._choose_cycle(
            cycles,
            self.attribute_controller.orientation_counts,
        )

        base = self.create_start_figure(
            x=self.random.randint(
                0,
                GRID_SIZE - 1,
            ),
            y=self.random.randint(
                0,
                GRID_SIZE - 1,
            ),
        )

        start = type(base)(
            shape=base.shape,
            x=base.x,
            y=base.y,
            rotation=base.rotation,
            size=base.size,
            colour=base.colour,
            orientation=orientation_cycle[0],
        )

        rules = RuleSet(
            orientation_cycle=orientation_cycle,
        )

        return PatternDefinition(
            family="orientation_cycle",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=4,
        )


    def create_movement_rotation(
        self,
        difficulty: str = "medium",
    ) -> PatternDefinition:

        movement = self.random.choice([
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
        ])

        sequence_length = 4

        x, y = self.safe_start_for_movement(
            movement,
            sequence_length,
        )

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
            rotation_step=self.random.choice([
                90,
                -90,
            ]),
            boundary="stop",
        )

        return PatternDefinition(
            family="movement_rotation",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=sequence_length,
        )

    # --------------------------------------------------------

    def create_movement_colour(
        self,
        difficulty: str = "medium",
    ) -> PatternDefinition:

        movement = self.random.choice([
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
        ])

        sequence_length = 4

        x, y = self.safe_start_for_movement(
            movement,
            sequence_length,
        )

        colour_cycle = self._choose_cycle([
            (
                "black",
                "blue",
                "green",
            ),
            (
                "red",
                "orange",
                "purple",
            ),
            (
                "blue",
                "red",
                "green",
            ),
        ],
            self.attribute_controller.colour_counts
        )

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
            colour_cycle=colour_cycle,
            boundary="stop",
        )

        return PatternDefinition(
            family="movement_colour",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=sequence_length,
        )

    # --------------------------------------------------------

    def create_rotation_colour(
        self,
        difficulty: str = "medium",
    ) -> PatternDefinition:

        colour_cycle = self._choose_cycle([
            (
                "black",
                "blue",
                "green",
            ),
            (
                "red",
                "orange",
                "purple",
            ),
            (
                "green",
                "red",
                "blue",
            ),
        ],
            self.attribute_controller.colour_counts
        )

        start = self.create_start_figure()

        rules = RuleSet(
            rotation_step=self.random.choice([
                90,
                -90,
            ]),
            colour_cycle=colour_cycle,
        )

        return PatternDefinition(
            family="rotation_colour",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=4,
        )

    # --------------------------------------------------------

    def create_movement_shape(
        self,
        difficulty: str = "medium",
    ) -> PatternDefinition:

        movement = self.random.choice([
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
        ])

        sequence_length = 4

        x, y = self.safe_start_for_movement(
            movement,
            sequence_length,
        )

        shape_cycle = self._choose_cycle([
            (
                "circle",
                "square",
                "triangle",
            ),
            (
                "triangle",
                "diamond",
                "hexagon",
            ),
            (
                "square",
                "diamond",
                "circle",
            ),
        ],
            self.attribute_controller.shape_counts
        )

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
            shape_cycle=shape_cycle,
            boundary="stop",
        )

        return PatternDefinition(
            family="movement_shape",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=sequence_length,
        )

    # --------------------------------------------------------

    def create_rotation_shape(
        self,
        difficulty: str = "medium",
    ) -> PatternDefinition:

        shape_cycle = self._choose_cycle([
            (
                "circle",
                "triangle",
                "square",
            ),
            (
                "triangle",
                "diamond",
                "hexagon",
            ),
        ],
            self.attribute_controller.shape_counts
        )

        start = self.create_start_figure()

        rules = RuleSet(
            rotation_step=self.random.choice([
                90,
                -90,
            ]),
            shape_cycle=shape_cycle,
        )

        return PatternDefinition(
            family="rotation_shape",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=4,
        )

    # ========================================================
    # HARD PATTERNS
    # ========================================================

    def create_movement_rotation_colour(
        self,
        difficulty: str = "hard",
    ) -> PatternDefinition:

        movement = self.random.choice([
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
        ])

        sequence_length = 4

        x, y = self.safe_start_for_movement(
            movement,
            sequence_length,
        )

        colour_cycle = self._choose_cycle([
            (
                "black",
                "blue",
                "green",
            ),
            (
                "red",
                "orange",
                "purple",
            ),
            (
                "green",
                "purple",
                "red",
            ),
        ],
            self.attribute_controller.colour_counts
        )

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
            rotation_step=self.random.choice([
                90,
                -90,
            ]),
            colour_cycle=colour_cycle,
            boundary="stop",
        )

        return PatternDefinition(
            family="movement_rotation_colour",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=sequence_length,
        )

    # --------------------------------------------------------

    def create_movement_rotation_shape(
        self,
        difficulty: str = "hard",
    ) -> PatternDefinition:

        movement = self.random.choice([
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
        ])

        sequence_length = 4

        x, y = self.safe_start_for_movement(
            movement,
            sequence_length,
        )

        shape_cycle = self._choose_cycle([
            (
                "circle",
                "triangle",
                "square",
            ),
            (
                "triangle",
                "diamond",
                "hexagon",
            ),
            (
                "square",
                "circle",
                "diamond",
            ),
        ],
            self.attribute_controller.shape_counts
        )

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
            rotation_step=90,
            shape_cycle=shape_cycle,
            boundary="stop",
        )

        return PatternDefinition(
            family="movement_rotation_shape",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=sequence_length,
        )

    # --------------------------------------------------------

    def create_rotation_colour_shape(
        self,
        difficulty: str = "hard",
    ) -> PatternDefinition:

        colour_cycle = self._choose_cycle([
            (
                "black",
                "blue",
                "green",
            ),
            (
                "red",
                "orange",
                "purple",
            ),
            (
                "blue",
                "purple",
                "orange",
            ),
        ],
            self.attribute_controller.colour_counts
        )

        shape_cycle = self._choose_cycle([
            (
                "circle",
                "triangle",
                "square",
            ),
            (
                "triangle",
                "diamond",
                "hexagon",
            ),
            (
                "square",
                "circle",
                "diamond",
            ),
        ],
            self.attribute_controller.shape_counts
        )

        start = self.create_start_figure()

        rules = RuleSet(
            rotation_step=self.random.choice([
                90,
                -90,
            ]),
            colour_cycle=colour_cycle,
            shape_cycle=shape_cycle,
        )

        return PatternDefinition(
            family="rotation_colour_shape",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=4,
        )

    # --------------------------------------------------------

    def create_full_combination(
        self,
        difficulty: str = "hard",
    ) -> PatternDefinition:

        movement = self.random.choice([
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
        ])

        sequence_length = 4

        x, y = self.safe_start_for_movement(
            movement,
            sequence_length,
        )

        colour_cycle = self._choose_cycle([
            (
                "black",
                "blue",
                "green",
            ),
            (
                "red",
                "orange",
                "purple",
            ),
        ],
            self.attribute_controller.colour_counts
        )

        shape_cycle = self._choose_cycle([
            (
                "circle",
                "triangle",
                "diamond",
            ),
            (
                "square",
                "hexagon",
                "triangle",
            ),
        ],
            self.attribute_controller.shape_counts
        )

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
            rotation_step=90,
            colour_cycle=colour_cycle,
            shape_cycle=shape_cycle,
            boundary="stop",
        )

        return PatternDefinition(
            family="full_combination",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=sequence_length,
        )

    # ========================================================
    # BOUNDARY PATTERN
    # ========================================================

    def create_boundary_bounce(
        self,
        difficulty: str = "medium",
    ) -> PatternDefinition:

        """
        Create a boundary-bounce pattern with a synchronized
        colour cycle.

        Pure bouncing repeats positions by definition. A colour
        cycle makes each complete figure state unique while the
        underlying movement still follows the boundary-bounce rule.
        Complexity remains medium: movement + colour + boundary.
        """

        movement = self.random.choice([
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
        ])

        dx, dy = movement

        if dx > 0:
            x = GRID_SIZE - 2
        elif dx < 0:
            x = 1
        else:
            x = self.random.randint(
                1,
                GRID_SIZE - 2,
            )

        if dy > 0:
            y = GRID_SIZE - 2
        elif dy < 0:
            y = 1
        else:
            y = self.random.randint(
                1,
                GRID_SIZE - 2,
            )

        colour_cycle = self._choose_cycle([
            (
                "black",
                "blue",
                "green",
            ),
            (
                "red",
                "orange",
                "purple",
            ),
            (
                "blue",
                "green",
                "red",
            ),
            (
                "purple",
                "black",
                "orange",
            ),
        ],
            self.attribute_controller.colour_counts
        )

        base = self.create_start_figure(
            x=x,
            y=y,
        )

        # Start at the first colour in the cycle so the sequence
        # follows a clean deterministic cycle from the first figure.
        start = type(base)(
            shape=base.shape,
            x=base.x,
            y=base.y,
            rotation=base.rotation,
            size=base.size,
            colour=colour_cycle[0],
            orientation=base.orientation,
        )

        rules = RuleSet(
            movement=movement,
            colour_cycle=colour_cycle,
            boundary="bounce",
        )

        return PatternDefinition(
            family="boundary_bounce",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=5,
        )

    # ========================================================
    # FAMILY LISTS
    # ========================================================

    EASY_FAMILIES = (
        "horizontal_movement",
        "vertical_movement",
        "diagonal_movement",
        "rotation",
        "colour_cycle",
        "shape_cycle",
        "orientation_cycle",
    )

    MEDIUM_FAMILIES = (
        "movement_rotation",
        "movement_colour",
        "rotation_colour",
        "movement_shape",
        "rotation_shape",
        "boundary_bounce",
    )

    HARD_FAMILIES = (
        "movement_rotation_colour",
        "movement_rotation_shape",
        "rotation_colour_shape",
        "full_combination",
    )

    # ========================================================
    # RANDOM PATTERN
    # ========================================================

    def random_pattern(
        self,
        difficulty: str,
    ) -> PatternDefinition:

        if difficulty == "easy":

            families = self.EASY_FAMILIES

        elif difficulty == "medium":

            families = self.MEDIUM_FAMILIES

        elif difficulty == "hard":

            families = self.HARD_FAMILIES

        else:

            raise ValueError(
                "Difficulty must be "
                "'easy', 'medium', or 'hard'."
            )

        family = self.random.choice(
            families
        )

        return self.create_pattern(
            family=family,
            difficulty=difficulty,
        )


    # ========================================================
    # GENERATE SPECIFIC FAMILY
    # ========================================================

    def generate_family(
        self,
        family: str,
        difficulty: Optional[str] = None,
    ) -> PatternDefinition:
        """
        Generate a pattern from one explicitly requested family.

        This method is used by the DiversityController so the
        bank generator can deliberately balance pattern families
        instead of relying only on random selection.

        If difficulty is omitted, it is automatically determined
        from the family list.
        """

        # ----------------------------------------------------
        # Determine difficulty automatically when not supplied
        # ----------------------------------------------------

        if difficulty is None:

            if family in self.EASY_FAMILIES:

                difficulty = "easy"

            elif family in self.MEDIUM_FAMILIES:

                difficulty = "medium"

            elif family in self.HARD_FAMILIES:

                difficulty = "hard"

            else:

                raise ValueError(
                    f"Unknown pattern family: {family}"
                )

        # ----------------------------------------------------
        # Validate family belongs to the requested difficulty
        # ----------------------------------------------------

        if difficulty == "easy":

            valid_families = self.EASY_FAMILIES

        elif difficulty == "medium":

            valid_families = self.MEDIUM_FAMILIES

        elif difficulty == "hard":

            valid_families = self.HARD_FAMILIES

        else:

            raise ValueError(
                "Difficulty must be "
                "'easy', 'medium', or 'hard'."
            )

        if family not in valid_families:

            raise ValueError(
                f"Pattern family '{family}' "
                f"does not belong to difficulty "
                f"'{difficulty}'."
            )

        # ----------------------------------------------------
        # create_pattern() already provides direct family
        # dispatch, so no random retry loop is necessary.
        # ----------------------------------------------------

        return self.create_pattern(
            family=family,
            difficulty=difficulty,
        )


# ============================================================
# TEST
# ============================================================

def print_pattern(
    pattern: PatternDefinition,
) -> None:

    print("\n" + "-" * 60)

    print(
        f"Family:       {pattern.family}"
    )

    print(
        f"Difficulty:   {pattern.difficulty}"
    )

    print(
        f"Sequence:     {pattern.sequence_length}"
    )

    print(
        f"Start Figure: {pattern.start_figure.signature()}"
    )

    print(
        f"Rules:        {pattern.rules.signature()}"
    )

    print(
        f"Signature:    {pattern.signature()}"
    )



def run_rotation_regression_test() -> None:
    """
    Verify pure rotation at the engine and internal-question levels.

    The validator works on Figure objects. The public
    build_complete_figure_question() function intentionally serializes
    figures for frontend use, so this regression test uses the internal
    build_figure_question() representation.
    """

    from generator import (
        generate_rule_set_sequence,
        build_figure_question,
        validate_figure_question,
    )

    print("=" * 60)
    print("ROTATION REGRESSION TEST")
    print("=" * 60)

    factory = PatternFactory(seed=98765)

    for index in range(100):

        pattern = factory.generate_family(
            family="rotation",
            difficulty="easy",
        )

        assert pattern.start_figure.shape == "triangle"
        assert pattern.start_figure.rotation in (0, 90, 180, 270)
        assert pattern.rules.rotation_step in (90, -90)
        assert pattern.sequence_length == 3

        # Generate the actual internal sequence.
        sequence = generate_rule_set_sequence(
            start_figure=pattern.start_figure,
            rules=pattern.rules,
            length=pattern.sequence_length,
        )

        visible = sequence[:-1]

        # The next figure is the actual ground-truth answer.
        from generator import get_next_figure_from_rule_set

        answer = get_next_figure_from_rule_set(
            sequence=sequence,
            rules=pattern.rules,
        )

        visible_signatures = [
            figure.signature()
            for figure in visible
        ]

        assert len(visible_signatures) == len(
            set(visible_signatures)
        ), (
            f"Repeated visible figure at iteration {index}: "
            f"{visible_signatures}"
        )

        assert answer.signature() not in set(
            visible_signatures
        ), (
            f"Answer repeats visible sequence at iteration "
            f"{index}: {answer.signature()}"
        )

        # Build the internal Figure-object question that the validator
        # is designed to validate.
        question = build_figure_question(
            start_figure=pattern.start_figure,
            rule=pattern.rules,
            difficulty="easy",
            sequence_length=pattern.sequence_length,
        )

        valid, errors = validate_figure_question(question)

        assert valid, (
            f"Complete rotation question rejected at iteration "
            f"{index}: {errors}"
        )

    print("100 complete rotation questions checked.")
    print("No repeated visible figures detected.")
    print("No answer-in-visible-sequence errors detected.")
    print("Validator accepted all 100 questions.")
    print("ROTATION REGRESSION TEST PASSED")
    print("=" * 60)



def run_colour_cycle_regression_test() -> None:
    """
    Generate 100 complete colour-cycle questions and verify that
    visible figures and the missing answer never repeat.
    """

    from generator import (
        SequenceRule,
        build_figure_question,
        validate_figure_question,
    )

    print("=" * 60)
    print("COLOUR CYCLE REGRESSION TEST")
    print("=" * 60)

    factory = PatternFactory(seed=13579)

    for index in range(100):

        pattern = factory.generate_family(
            family="colour_cycle",
            difficulty="easy",
        )

        assert len(pattern.rules.colour_cycle) == 5
        assert pattern.sequence_length == 4
        assert (
            pattern.start_figure.colour
            == pattern.rules.colour_cycle[0]
        )

        question = build_figure_question(
            start_figure=pattern.start_figure,
            rule=SequenceRule(
                colour_cycle=pattern.rules.colour_cycle,
            ),
            difficulty="easy",
            sequence_length=pattern.sequence_length,
        )

        valid, errors = validate_figure_question(question)

        assert valid, (
            f"Colour-cycle question rejected at iteration "
            f"{index}: {errors}"
        )

    print("100 complete colour-cycle questions checked.")
    print("No repeated figures detected.")
    print("No answer-in-visible-sequence errors detected.")
    print("Validator accepted all 100 questions.")
    print("COLOUR CYCLE REGRESSION TEST PASSED")
    print("=" * 60)





def run_shape_cycle_regression_test() -> None:
    """
    Generate 100 complete shape-cycle questions and verify that
    visible figures and the missing answer never repeat.
    """

    from generator import (
        SequenceRule,
        build_figure_question,
        validate_figure_question,
    )

    print("=" * 60)
    print("SHAPE CYCLE REGRESSION TEST")
    print("=" * 60)

    factory = PatternFactory(seed=97531)

    for index in range(100):

        pattern = factory.generate_family(
            family="shape_cycle",
            difficulty="easy",
        )

        assert len(pattern.rules.shape_cycle) == 5
        assert pattern.sequence_length == 4
        assert (
            pattern.start_figure.shape
            == pattern.rules.shape_cycle[0]
        )

        question = build_figure_question(
            start_figure=pattern.start_figure,
            rule=SequenceRule(
                shape_cycle=pattern.rules.shape_cycle,
            ),
            difficulty="easy",
            sequence_length=pattern.sequence_length,
        )

        valid, errors = validate_figure_question(question)

        assert valid, (
            f"Shape-cycle question rejected at iteration "
            f"{index}: {errors}"
        )

    print("100 complete shape-cycle questions checked.")
    print("No repeated figures detected.")
    print("No answer-in-visible-sequence errors detected.")
    print("Validator accepted all 100 questions.")
    print("SHAPE CYCLE REGRESSION TEST PASSED")
    print("=" * 60)




def run_orientation_cycle_regression_test() -> None:
    """Validate 100 complete orientation-cycle questions."""

    from generator import (
        SequenceRule,
        build_figure_question,
        validate_figure_question,
    )

    print("=" * 60)
    print("ORIENTATION CYCLE REGRESSION TEST")
    print("=" * 60)

    factory = PatternFactory(seed=86420)

    for index in range(100):
        pattern = factory.generate_family(
            family="orientation_cycle",
            difficulty="easy",
        )

        assert len(pattern.rules.orientation_cycle) == 5
        assert pattern.sequence_length == 4
        assert (
            pattern.start_figure.orientation
            == pattern.rules.orientation_cycle[0]
        )

        question = build_figure_question(
            start_figure=pattern.start_figure,
            rule=SequenceRule(
                orientation_cycle=pattern.rules.orientation_cycle,
            ),
            difficulty="easy",
            sequence_length=pattern.sequence_length,
        )

        valid, errors = validate_figure_question(question)

        assert valid, (
            f"Orientation-cycle question rejected at iteration "
            f"{index}: {errors}"
        )

    print("100 complete orientation-cycle questions checked.")
    print("No repeated figures detected.")
    print("No answer-in-visible-sequence errors detected.")
    print("Validator accepted all 100 questions.")
    print("ORIENTATION CYCLE REGRESSION TEST PASSED")
    print("=" * 60)


if __name__ == "__main__":






    run_orientation_cycle_regression_test()
    run_shape_cycle_regression_test()
    run_colour_cycle_regression_test()
    run_rotation_regression_test()
    print("=" * 60)
    print("dMAT PATTERN FACTORY")
    print("=" * 60)

    factory = PatternFactory(
        seed=42
    )

    # --------------------------------------------------------
    # Test every family
    # --------------------------------------------------------

    print("\nEASY PATTERNS")

    for family in factory.EASY_FAMILIES:

        pattern = factory.create_pattern(
            family,
            "easy",
        )

        print_pattern(pattern)

    print("\nMEDIUM PATTERNS")

    for family in factory.MEDIUM_FAMILIES:

        pattern = factory.create_pattern(
            family,
            "medium",
        )

        print_pattern(pattern)

    print("\nHARD PATTERNS")

    for family in factory.HARD_FAMILIES:

        pattern = factory.create_pattern(
            family,
            "hard",
        )

        print_pattern(pattern)

    # --------------------------------------------------------
    # Direct family generation
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("DIRECT FAMILY GENERATION TEST")
    print("=" * 60)

    direct_test_families = [
        ("horizontal_movement", "easy"),
        ("rotation", "easy"),
        ("movement_rotation", "medium"),
        ("boundary_bounce", "medium"),
        ("movement_rotation_colour", "hard"),
        ("full_combination", "hard"),
    ]

    for family, difficulty in direct_test_families:

        pattern = factory.generate_family(
            family=family,
            difficulty=difficulty,
        )

        print(
            f"Requested: {family:30} | "
            f"Generated: {pattern.family:30} | "
            f"Difficulty: {pattern.difficulty}"
        )

        assert pattern.family == family
        assert pattern.difficulty == difficulty

    print(
        "DIRECT FAMILY GENERATION TEST PASSED"
    )

    # --------------------------------------------------------
    # Random generation
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("RANDOM PATTERN TEST")
    print("=" * 60)

    for difficulty in (
        "easy",
        "medium",
        "hard",
    ):

        print(
            f"\nGenerating 5 random "
            f"{difficulty.upper()} patterns..."
        )

        for index in range(5):

            pattern = factory.random_pattern(
                difficulty
            )

            print(
                f"{index + 1}. "
                f"{pattern.family} | "
                f"{pattern.rules.signature()}"
            )

    print("\n" + "=" * 60)
    print("PATTERN FACTORY TEST COMPLETE")
    print("=" * 60)
