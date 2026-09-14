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
    ):

        self.random = random.Random(seed)

    # ========================================================
    # RANDOM BASIC VALUES
    # ========================================================

    def random_shape(self) -> str:

        return self.random.choice(SHAPES)

    def random_colour(self) -> str:

        return self.random.choice(COLOURS)

    def random_orientation(self) -> str:

        return self.random.choice(ORIENTATIONS)

    def random_rotation(self) -> int:

        return self.random.choice(ROTATIONS)

    # ========================================================
    # START FIGURE
    # ========================================================

    def create_start_figure(
        self,
        x: Optional[int] = None,
        y: Optional[int] = None,
    ) -> Figure:

        return Figure(
            shape=self.random_shape(),
            x=(
                self.random.randint(0, GRID_SIZE - 1)
                if x is None
                else x
            ),
            y=(
                self.random.randint(0, GRID_SIZE - 1)
                if y is None
                else y
            ),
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

        return method(
            difficulty
        )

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

        rotation_step = self.random.choice([
            90,
            -90,
            180,
        ])

        start = self.create_start_figure()

        rules = RuleSet(
            rotation_step=rotation_step,
        )

        return PatternDefinition(
            family="rotation",
            difficulty=difficulty,
            start_figure=start,
            rules=rules,
            sequence_length=4,
        )

    # --------------------------------------------------------

    def create_colour_cycle(
        self,
        difficulty: str = "easy",
    ) -> PatternDefinition:

        cycles = [
            ("black", "blue", "green"),
            ("red", "orange", "purple"),
            ("blue", "green", "red"),
            ("purple", "black", "orange"),
        ]

        colour_cycle = self.random.choice(
            cycles
        )

        start = self.create_start_figure(
            x=self.random.randint(
                0,
                GRID_SIZE - 1,
            ),
            y=self.random.randint(
                0,
                GRID_SIZE - 1,
            ),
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

        cycles = [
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
                "circle",
                "diamond",
            ),
            (
                "hexagon",
                "triangle",
                "square",
            ),
        ]

        shape_cycle = self.random.choice(
            cycles
        )

        start = self.create_start_figure()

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

        orientation_cycle = self.random.choice([
            (
                "horizontal",
                "vertical",
            ),
            (
                "vertical",
                "horizontal",
            ),
        ])

        start = self.create_start_figure()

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

    # ========================================================
    # MEDIUM PATTERNS
    # ========================================================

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

        colour_cycle = self.random.choice([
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
        ])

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

        colour_cycle = self.random.choice([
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
        ])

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

        shape_cycle = self.random.choice([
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
        ])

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

        shape_cycle = self.random.choice([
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
        ])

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

        colour_cycle = self.random.choice([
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
        ])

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

        shape_cycle = self.random.choice([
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
        ])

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

        colour_cycle = self.random.choice([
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
        ])

        shape_cycle = self.random.choice([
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
        ])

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

        colour_cycle = self.random.choice([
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
        ])

        shape_cycle = self.random.choice([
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
        ])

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

        movement = self.random.choice([
            (1, 0),
            (-1, 0),
            (0, 1),
            (0, -1),
        ])

        dx, dy = movement

        # Start close enough to the boundary to make
        # bouncing behaviour visible.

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

        start = self.create_start_figure(
            x=x,
            y=y,
        )

        rules = RuleSet(
            movement=movement,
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


if __name__ == "__main__":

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
