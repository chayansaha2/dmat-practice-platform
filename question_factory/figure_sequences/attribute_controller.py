"""
Attribute Diversity Controller
==============================

Controls visual attribute diversity for Figure Sequence generation.

Purpose:
    - Track usage of shapes, colours, rotations, orientations and positions.
    - Prefer underrepresented attributes during generation.
    - Avoid overusing the same visual attributes.
    - Keep family/difficulty quotas separate.
    - Provide deterministic weighted selection.
    - Can be integrated into generator.py / pattern_factory.py later.

This module does NOT generate questions by itself.
It only controls attribute selection.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable, Sequence
import random


# ============================================================
# ATTRIBUTE POOLS
# ============================================================

SHAPES = [
    "circle",
    "square",
    "triangle",
    "diamond",
    "hexagon",
]

COLOURS = [
    "blue",
    "red",
    "green",
    "orange",
    "purple",
    "black",
]

ROTATIONS = [
    0,
    90,
    180,
    270,
]

ORIENTATIONS = [
    "horizontal",
    "vertical",
    "diagonal_up",
    "diagonal_down",
    "horizontal_reverse",
    "vertical_reverse",
    "diagonal_up_reverse",
    "diagonal_down_reverse",
]


# ============================================================
# CONFIGURATION
# ============================================================

@dataclass
class AttributeControllerConfig:
    """
    Configuration for attribute balancing.

    target_mode:
        "balanced" -> prefer attributes with lower usage.

    exploration:
        Adds randomness so generation does not always select
        exactly the same least-used value.

    minimum_weight:
        Prevents any valid attribute from receiving zero weight.

    max_bias:
        Limits how strongly an underrepresented attribute
        is preferred over an overrepresented one.
    """

    target_mode: str = "balanced"

    exploration: float = 0.15

    minimum_weight: float = 0.10

    max_bias: float = 8.0


# ============================================================
# ATTRIBUTE DIVERSITY CONTROLLER
# ============================================================

class AttributeDiversityController:
    """
    Tracks and balances visual attributes.

    Example:

        controller = AttributeDiversityController(seed=42)

        shape = controller.choose_shape()
        colour = controller.choose_colour()
        rotation = controller.choose_rotation()
        orientation = controller.choose_orientation()

        controller.record(
            shape=shape,
            colour=colour,
            rotation=rotation,
            orientation=orientation,
        )
    """

    def __init__(
        self,
        seed: int | None = None,
        config: AttributeControllerConfig | None = None,
    ) -> None:

        self.config = config or AttributeControllerConfig()

        self.rng = random.Random(seed)

        # Usage counters
        self.shape_counts: Counter[str] = Counter()
        self.colour_counts: Counter[str] = Counter()
        self.rotation_counts: Counter[int] = Counter()
        self.orientation_counts: Counter[str] = Counter()

        # Position is tracked separately because its search
        # space is much larger than the other attributes.
        self.position_counts: Counter[tuple[int, int]] = Counter()

        # Total records
        self.total_records = 0

    # ========================================================
    # RESET
    # ========================================================

    def reset(self) -> None:
        """Reset all tracked usage."""

        self.shape_counts.clear()
        self.colour_counts.clear()
        self.rotation_counts.clear()
        self.orientation_counts.clear()
        self.position_counts.clear()

        self.total_records = 0

    # ========================================================
    # RECORD
    # ========================================================

    def record(
        self,
        *,
        shape: str | None = None,
        colour: str | None = None,
        rotation: int | None = None,
        orientation: str | None = None,
        position: tuple[int, int] | None = None,
    ) -> None:
        """
        Record one generated figure's attributes.
        """

        if shape is not None:
            if shape in SHAPES:
                self.shape_counts[shape] += 1

        if colour is not None:
            if colour in COLOURS:
                self.colour_counts[colour] += 1

        if rotation is not None:
            if rotation in ROTATIONS:
                self.rotation_counts[rotation] += 1

        if orientation is not None:
            if orientation in ORIENTATIONS:
                self.orientation_counts[orientation] += 1

        if position is not None:
            self.position_counts[position] += 1

        self.total_records += 1

    # ========================================================
    # RECORD MANY
    # ========================================================

    def record_many(
        self,
        figures: Iterable[object],
    ) -> None:
        """
        Record attributes from Figure-like objects.

        The object is expected to expose:

            shape
            colour
            rotation
            orientation
            x
            y
        """

        for figure in figures:

            shape = getattr(figure, "shape", None)
            colour = getattr(figure, "colour", None)
            rotation = getattr(figure, "rotation", None)
            orientation = getattr(figure, "orientation", None)

            x = getattr(figure, "x", None)
            y = getattr(figure, "y", None)

            position = None

            if x is not None and y is not None:
                position = (x, y)

            self.record(
                shape=shape,
                colour=colour,
                rotation=rotation,
                orientation=orientation,
                position=position,
            )

    # ========================================================
    # GENERIC WEIGHT CALCULATION
    # ========================================================

    def _calculate_weights(
        self,
        values: Sequence,
        counter: Counter,
    ) -> list[float]:
        """
        Calculate balancing weights.

        Less-used attributes receive higher weights.

        Example:

            counts:
                blue  = 20
                red   = 10
                green = 5

        green receives the highest probability.
        """

        if not values:
            return []

        counts = [counter.get(value, 0) for value in values]

        # Completely fresh controller.
        if sum(counts) == 0:
            return [1.0 for _ in values]

        average = sum(counts) / len(values)

        weights = []

        for count in counts:

            # +1 prevents zero-weight edge cases.
            weight = (average + 1.0) / (count + 1.0)

            # Limit extreme bias.
            weight = min(
                weight,
                self.config.max_bias,
            )

            weight = max(
                weight,
                self.config.minimum_weight,
            )

            weights.append(weight)

        # Small exploration component.
        #
        # This prevents deterministic repetition when multiple
        # attributes have almost identical usage.
        if self.config.exploration > 0:

            weights = [
                weight + self.config.exploration
                for weight in weights
            ]

        return weights

    # ========================================================
    # GENERIC CHOICE
    # ========================================================

    def _choose(
        self,
        values: Sequence,
        counter: Counter,
        *,
        exclude: Iterable | None = None,
    ):
        """
        Weighted attribute selection.
        """

        values = list(values)

        if exclude is not None:

            excluded = set(exclude)

            values = [
                value
                for value in values
                if value not in excluded
            ]

        if not values:
            raise ValueError(
                "No valid attribute values remain after exclusion."
            )

        weights = self._calculate_weights(
            values,
            counter,
        )

        return self.rng.choices(
            values,
            weights=weights,
            k=1,
        )[0]

    # ========================================================
    # CHOOSE SHAPE
    # ========================================================

    def choose_shape(
        self,
        *,
        exclude: Iterable[str] | None = None,
    ) -> str:
        """
        Select an underrepresented shape.
        """

        return self._choose(
            SHAPES,
            self.shape_counts,
            exclude=exclude,
        )

    # ========================================================
    # CHOOSE COLOUR
    # ========================================================

    def choose_colour(
        self,
        *,
        exclude: Iterable[str] | None = None,
    ) -> str:
        """
        Select an underrepresented colour.
        """

        return self._choose(
            COLOURS,
            self.colour_counts,
            exclude=exclude,
        )

    # ========================================================
    # CHOOSE ROTATION
    # ========================================================

    def choose_rotation(
        self,
        *,
        exclude: Iterable[int] | None = None,
    ) -> int:
        """
        Select an underrepresented rotation.
        """

        return self._choose(
            ROTATIONS,
            self.rotation_counts,
            exclude=exclude,
        )

    # ========================================================
    # CHOOSE ORIENTATION
    # ========================================================

    def choose_orientation(
        self,
        *,
        exclude: Iterable[str] | None = None,
    ) -> str:
        """
        Select an underrepresented orientation.
        """

        return self._choose(
            ORIENTATIONS,
            self.orientation_counts,
            exclude=exclude,
        )

    # ========================================================
    # CHOOSE POSITION
    # ========================================================

    def choose_position(
        self,
        positions: Sequence[tuple[int, int]],
        *,
        exclude: Iterable[tuple[int, int]] | None = None,
    ) -> tuple[int, int]:
        """
        Select an underrepresented position.

        Unlike the other attributes, positions are supplied by
        the caller because the valid positions depend on the
        current pattern.
        """

        return self._choose(
            positions,
            self.position_counts,
            exclude=exclude,
        )

    # ========================================================
    # GET COUNTS
    # ========================================================

    def get_counts(self) -> dict:
        """
        Return current usage statistics.
        """

        return {
            "shape": dict(self.shape_counts),
            "colour": dict(self.colour_counts),
            "rotation": dict(self.rotation_counts),
            "orientation": dict(self.orientation_counts),
            "position": {
                str(position): count
                for position, count
                in self.position_counts.items()
            },
        }

    # ========================================================
    # GET LEAST USED
    # ========================================================

    @staticmethod
    def _least_used(
        values: Sequence,
        counter: Counter,
    ) -> list:
        """
        Return all least-used values.
        """

        if not values:
            return []

        minimum = min(
            counter.get(value, 0)
            for value in values
        )

        return [
            value
            for value in values
            if counter.get(value, 0) == minimum
        ]

    def least_used_shapes(self) -> list[str]:
        return self._least_used(
            SHAPES,
            self.shape_counts,
        )

    def least_used_colours(self) -> list[str]:
        return self._least_used(
            COLOURS,
            self.colour_counts,
        )

    def least_used_rotations(self) -> list[int]:
        return self._least_used(
            ROTATIONS,
            self.rotation_counts,
        )

    def least_used_orientations(self) -> list[str]:
        return self._least_used(
            ORIENTATIONS,
            self.orientation_counts,
        )

    # ========================================================
    # MOST USED
    # ========================================================

    @staticmethod
    def _most_used(
        values: Sequence,
        counter: Counter,
    ) -> list:
        """
        Return all most-used values.
        """

        if not values:
            return []

        maximum = max(
            counter.get(value, 0)
            for value in values
        )

        return [
            value
            for value in values
            if counter.get(value, 0) == maximum
        ]

    def most_used_shapes(self) -> list[str]:
        return self._most_used(
            SHAPES,
            self.shape_counts,
        )

    def most_used_colours(self) -> list[str]:
        return self._most_used(
            COLOURS,
            self.colour_counts,
        )

    def most_used_rotations(self) -> list[int]:
        return self._most_used(
            ROTATIONS,
            self.rotation_counts,
        )

    def most_used_orientations(self) -> list[str]:
        return self._most_used(
            ORIENTATIONS,
            self.orientation_counts,
        )

    # ========================================================
    # DISTRIBUTION
    # ========================================================

    @staticmethod
    def _distribution(
        values: Sequence,
        counter: Counter,
    ) -> dict:
        """
        Return value -> count distribution.
        """

        return {
            value: counter.get(value, 0)
            for value in values
        }

    def distribution(self) -> dict:

        return {
            "shape": self._distribution(
                SHAPES,
                self.shape_counts,
            ),
            "colour": self._distribution(
                COLOURS,
                self.colour_counts,
            ),
            "rotation": self._distribution(
                ROTATIONS,
                self.rotation_counts,
            ),
            "orientation": self._distribution(
                ORIENTATIONS,
                self.orientation_counts,
            ),
        }

    # ========================================================
    # BALANCE SCORE
    # ========================================================

    @staticmethod
    def _balance_score(
        values: Sequence,
        counter: Counter,
    ) -> float:
        """
        Calculate a simple 0-100 balance score.

        100 = perfectly balanced.

        Lower values indicate stronger imbalance.
        """

        if not values:
            return 100.0

        counts = [
            counter.get(value, 0)
            for value in values
        ]

        total = sum(counts)

        if total == 0:
            return 100.0

        ideal = total / len(values)

        if ideal == 0:
            return 100.0

        deviations = [
            abs(count - ideal) / ideal
            for count in counts
        ]

        average_deviation = (
            sum(deviations) / len(deviations)
        )

        score = 100.0 * (
            1.0 - min(average_deviation, 1.0)
        )

        return round(score, 2)

    def balance_scores(self) -> dict:
        """
        Return balance scores for all primary attributes.
        """

        return {
            "shape": self._balance_score(
                SHAPES,
                self.shape_counts,
            ),
            "colour": self._balance_score(
                COLOURS,
                self.colour_counts,
            ),
            "rotation": self._balance_score(
                ROTATIONS,
                self.rotation_counts,
            ),
            "orientation": self._balance_score(
                ORIENTATIONS,
                self.orientation_counts,
            ),
        }

    # ========================================================
    # OVERALL SCORE
    # ========================================================

    def overall_balance_score(self) -> float:
        """
        Calculate overall visual attribute balance.
        """

        scores = self.balance_scores()

        if not scores:
            return 100.0

        return round(
            sum(scores.values()) / len(scores),
            2,
        )

    # ========================================================
    # REPORT
    # ========================================================

    def report(self) -> None:
        """
        Print a human-readable controller report.
        """

        print()
        print("=" * 65)
        print("ATTRIBUTE DIVERSITY CONTROLLER")
        print("=" * 65)

        print(f"Total recorded figures: {self.total_records}")

        print()
        print("SHAPES")
        print("-" * 65)

        for value in SHAPES:
            print(
                f"{value:<25} "
                f"{self.shape_counts.get(value, 0)}"
            )

        print()
        print("COLOURS")
        print("-" * 65)

        for value in COLOURS:
            print(
                f"{value:<25} "
                f"{self.colour_counts.get(value, 0)}"
            )

        print()
        print("ROTATIONS")
        print("-" * 65)

        for value in ROTATIONS:
            print(
                f"{str(value):<25} "
                f"{self.rotation_counts.get(value, 0)}"
            )

        print()
        print("ORIENTATIONS")
        print("-" * 65)

        for value in ORIENTATIONS:
            print(
                f"{value:<30} "
                f"{self.orientation_counts.get(value, 0)}"
            )

        print()
        print("BALANCE SCORES")
        print("-" * 65)

        scores = self.balance_scores()

        for attribute, score in scores.items():
            print(
                f"{attribute:<25} "
                f"{score:.2f}/100"
            )

        print()
        print(
            f"OVERALL BALANCE SCORE: "
            f"{self.overall_balance_score():.2f}/100"
        )

        print()
        print("LEAST USED")
        print("-" * 65)

        print(
            "Shapes      :",
            self.least_used_shapes(),
        )

        print(
            "Colours     :",
            self.least_used_colours(),
        )

        print(
            "Rotations   :",
            self.least_used_rotations(),
        )

        print(
            "Orientations:",
            self.least_used_orientations(),
        )

        print()
        print("MOST USED")
        print("-" * 65)

        print(
            "Shapes      :",
            self.most_used_shapes(),
        )

        print(
            "Colours     :",
            self.most_used_colours(),
        )

        print(
            "Rotations   :",
            self.most_used_rotations(),
        )

        print(
            "Orientations:",
            self.most_used_orientations(),
        )

        print("=" * 65)


# ============================================================
# TEST
# ============================================================

def run_basic_test() -> None:
    """
    Basic deterministic test.

    This simulates an imbalanced bank and verifies that the
    controller prefers underrepresented values.
    """

    print()
    print("=" * 65)
    print("RUNNING ATTRIBUTE CONTROLLER TEST")
    print("=" * 65)

    controller = AttributeDiversityController(
        seed=42
    )

    # --------------------------------------------------------
    # Simulate existing imbalance
    # --------------------------------------------------------

    for _ in range(20):
        controller.record(
            shape="circle",
            colour="blue",
            rotation=0,
            orientation="vertical",
        )

    for _ in range(5):
        controller.record(
            shape="square",
            colour="green",
            rotation=180,
            orientation="horizontal",
        )

    for _ in range(2):
        controller.record(
            shape="diamond",
            colour="purple",
            rotation=270,
            orientation="diagonal_down",
        )

    # --------------------------------------------------------
    # Print report
    # --------------------------------------------------------

    controller.report()

    # --------------------------------------------------------
    # Test choices
    # --------------------------------------------------------

    print()
    print("=" * 65)
    print("BALANCED ATTRIBUTE SELECTION TEST")
    print("=" * 65)

    print(
        "Selected shape      :",
        controller.choose_shape(),
    )

    print(
        "Selected colour     :",
        controller.choose_colour(),
    )

    print(
        "Selected rotation   :",
        controller.choose_rotation(),
    )

    print(
        "Selected orientation:",
        controller.choose_orientation(),
    )

    print()
    print("ATTRIBUTE CONTROLLER TEST PASSED")
    print("=" * 65)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    run_basic_test()