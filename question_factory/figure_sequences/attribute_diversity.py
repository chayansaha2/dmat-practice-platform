from __future__ import annotations

"""
dMAT Figure Sequence Attribute Diversity Controller

Purpose:
    Analyze visual attribute balance in the generated Figure Sequence bank.

Tracked attributes:
    - Shape
    - Colour
    - Rotation
    - Orientation
    - Starting position

This component is intentionally independent from the existing
Pattern Diversity Controller for now.

Phase 1:
    Analyze an existing bank.

Phase 2:
    Use the controller during generation to prefer underrepresented
    visual attributes.

It does NOT modify questions or the bank.
"""

from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Tuple
import json
import math


# ============================================================
# PATHS
# ============================================================

CURRENT_DIR = Path(__file__).resolve().parent

DEFAULT_BANK_PATH = (
    CURRENT_DIR
    / "data"
    / "figure_sequence_bank.jsonl"
)


# ============================================================
# EXPECTED ATTRIBUTE VALUES
# ============================================================

SHAPES = [
    "circle",
    "square",
    "triangle",
    "diamond",
    "hexagon",
]

COLOURS = [
    "black",
    "blue",
    "green",
    "red",
    "orange",
    "purple",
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
# ATTRIBUTE CONTROLLER
# ============================================================

class AttributeDiversityController:
    """
    Tracks and analyzes visual attribute diversity.

    The controller does not generate questions itself.

    It answers:

        Which visual attributes are overrepresented?

        Which visual attributes are underrepresented?

        How balanced is the current bank?
    """

    def __init__(self) -> None:

        self.shape_counts: Counter = Counter()

        self.colour_counts: Counter = Counter()

        self.rotation_counts: Counter = Counter()

        self.orientation_counts: Counter = Counter()

        self.position_counts: Counter = Counter()

        self.total_questions = 0

    # ========================================================
    # LOAD BANK
    # ========================================================

    def load_bank(
        self,
        bank_path: Path = DEFAULT_BANK_PATH,
    ) -> None:
        """
        Load a JSONL question bank and analyze its questions.
        """

        bank_path = Path(bank_path)

        if not bank_path.exists():
            raise FileNotFoundError(
                f"Bank file not found: {bank_path}"
            )

        self.reset()

        with bank_path.open(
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
                    question = json.loads(line)

                except json.JSONDecodeError as error:

                    raise RuntimeError(
                        f"Invalid JSON at line "
                        f"{line_number}: {error}"
                    ) from error

                if not isinstance(
                    question,
                    dict,
                ):
                    continue

                self.add_question(
                    question
                )

    # ========================================================
    # RESET
    # ========================================================

    def reset(self) -> None:

        self.shape_counts.clear()

        self.colour_counts.clear()

        self.rotation_counts.clear()

        self.orientation_counts.clear()

        self.position_counts.clear()

        self.total_questions = 0

    # ========================================================
    # ADD QUESTION
    # ========================================================

    def add_question(
        self,
        question: Dict[str, Any],
    ) -> None:
        """
        Extract visual attributes from one question.

        The bank stores:
            sequence_figures

        Each figure contains:
            shape
            x
            y
            rotation
            colour
            orientation

        We analyze every visible figure, including the answer figure
        when available.
        """

        figures: List[Dict[str, Any]] = []

        sequence = question.get(
            "sequence_figures",
            [],
        )

        if isinstance(
            sequence,
            list,
        ):
            figures.extend(
                sequence
            )

        answer = question.get(
            "answer_figure"
        )

        if isinstance(
            answer,
            dict,
        ):
            figures.append(
                answer
            )

        if not figures:
            return

        self.total_questions += 1

        # ----------------------------------------------------
        # Question-level aggregation
        # ----------------------------------------------------

        for figure in figures:

            if not isinstance(
                figure,
                dict,
            ):
                continue

            shape = figure.get(
                "shape"
            )

            colour = figure.get(
                "colour"
            )

            rotation = figure.get(
                "rotation"
            )

            orientation = figure.get(
                "orientation"
            )

            x = figure.get("x")
            y = figure.get("y")

            if shape is not None:
                self.shape_counts[
                    str(shape)
                ] += 1

            if colour is not None:
                self.colour_counts[
                    str(colour)
                ] += 1

            if rotation is not None:
                self.rotation_counts[
                    int(rotation) % 360
                ] += 1

            if orientation is not None:
                self.orientation_counts[
                    str(orientation)
                ] += 1

            if (
                x is not None
                and y is not None
            ):
                self.position_counts[
                    (int(x), int(y))
                ] += 1

    # ========================================================
    # COUNTER HELPERS
    # ========================================================

    @staticmethod
    def _distribution(
        counter: Counter,
        expected_values: List[Any],
    ) -> Dict[Any, int]:
        """
        Return a complete distribution including values
        that currently have zero occurrences.
        """

        return {
            value: counter.get(
                value,
                0,
            )
            for value in expected_values
        }

    # ========================================================
    # BALANCE SCORE
    # ========================================================

    @staticmethod
    def _balance_score(
        counter: Counter,
        expected_values: List[Any],
    ) -> float:
        """
        Calculate a normalized balance score from 0 to 100.

        100 = perfectly balanced.

        0 = extremely concentrated in one value.

        Uses normalized entropy, which is appropriate when
        categories have different numbers of possible states.
        """

        values = [
            counter.get(
                value,
                0,
            )
            for value in expected_values
        ]

        total = sum(values)

        if total == 0:
            return 0.0

        probabilities = [
            value / total
            for value in values
            if value > 0
        ]

        if len(expected_values) <= 1:
            return 100.0

        entropy = -sum(
            probability * math.log(
                probability
            )
            for probability in probabilities
        )

        max_entropy = math.log(
            len(expected_values)
        )

        if max_entropy == 0:
            return 100.0

        return (
            entropy
            / max_entropy
            * 100.0
        )

    # ========================================================
    # ATTRIBUTE SCORES
    # ========================================================

    def scores(self) -> Dict[str, float]:

        return {
            "shape": self._balance_score(
                self.shape_counts,
                SHAPES,
            ),
            "colour": self._balance_score(
                self.colour_counts,
                COLOURS,
            ),
            "rotation": self._balance_score(
                self.rotation_counts,
                ROTATIONS,
            ),
            "orientation": self._balance_score(
                self.orientation_counts,
                ORIENTATIONS,
            ),
        }

    # ========================================================
    # OVERALL SCORE
    # ========================================================

    def overall_score(self) -> float:
        """
        Overall visual attribute diversity score.

        Position is deliberately not included in the primary
        entropy score because the possible position space can
        become much larger than the other attribute spaces.
        """

        scores = self.scores()

        if not scores:
            return 0.0

        return (
            sum(scores.values())
            / len(scores)
        )

    # ========================================================
    # UNDERREPRESENTED VALUES
    # ========================================================

    @staticmethod
    def _underrepresented(
        counter: Counter,
        expected_values: List[Any],
    ) -> List[Any]:

        if not expected_values:
            return []

        total = sum(
            counter.get(
                value,
                0,
            )
            for value in expected_values
        )

        if total == 0:
            return list(
                expected_values
            )

        target = (
            total
            / len(expected_values)
        )

        return [
            value
            for value in expected_values
            if counter.get(
                value,
                0,
            ) < target
        ]

    # ========================================================
    # OVERREPRESENTED VALUES
    # ========================================================

    @staticmethod
    def _overrepresented(
        counter: Counter,
        expected_values: List[Any],
    ) -> List[Any]:

        if not expected_values:
            return []

        total = sum(
            counter.get(
                value,
                0,
            )
            for value in expected_values
        )

        if total == 0:
            return []

        target = (
            total
            / len(expected_values)
        )

        return [
            value
            for value in expected_values
            if counter.get(
                value,
                0,
            ) > target
        ]

    # ========================================================
    # REPORT
    # ========================================================

    def report(self) -> None:

        print()
        print("=" * 60)
        print("dMAT ATTRIBUTE DIVERSITY CONTROLLER")
        print("=" * 60)

        print()
        print(
            f"Questions analyzed: "
            f"{self.total_questions}"
        )

        # ----------------------------------------------------
        # Shape
        # ----------------------------------------------------

        print()
        print("-" * 60)
        print("SHAPE")
        print("-" * 60)

        for value, count in self._distribution(
            self.shape_counts,
            SHAPES,
        ).items():

            print(
                f"{value:<20} {count}"
            )

        # ----------------------------------------------------
        # Colour
        # ----------------------------------------------------

        print()
        print("-" * 60)
        print("COLOUR")
        print("-" * 60)

        for value, count in self._distribution(
            self.colour_counts,
            COLOURS,
        ).items():

            print(
                f"{value:<20} {count}"
            )

        # ----------------------------------------------------
        # Rotation
        # ----------------------------------------------------

        print()
        print("-" * 60)
        print("ROTATION")
        print("-" * 60)

        for value, count in self._distribution(
            self.rotation_counts,
            ROTATIONS,
        ).items():

            print(
                f"{str(value):<20} {count}"
            )

        # ----------------------------------------------------
        # Orientation
        # ----------------------------------------------------

        print()
        print("-" * 60)
        print("ORIENTATION")
        print("-" * 60)

        for value, count in self._distribution(
            self.orientation_counts,
            ORIENTATIONS,
        ).items():

            print(
                f"{value:<28} {count}"
            )

        # ----------------------------------------------------
        # Position
        # ----------------------------------------------------

        print()
        print("-" * 60)
        print("POSITION")
        print("-" * 60)

        for value, count in sorted(
            self.position_counts.items(),
            key=lambda item: (
                -item[1],
                str(item[0]),
            ),
        ):

            print(
                f"{str(value):<20} {count}"
            )

        # ----------------------------------------------------
        # Scores
        # ----------------------------------------------------

        scores = self.scores()

        print()
        print("-" * 60)
        print("BALANCE SCORES")
        print("-" * 60)

        for attribute, score in scores.items():

            print(
                f"{attribute:<20} "
                f"{score:>6.2f}/100"
            )

        overall = self.overall_score()

        print()
        print(
            f"OVERALL ATTRIBUTE SCORE: "
            f"{overall:.2f}/100"
        )

        # ----------------------------------------------------
        # Underrepresented
        # ----------------------------------------------------

        print()
        print("-" * 60)
        print("UNDERREPRESENTED VALUES")
        print("-" * 60)

        under = {
            "shape": self._underrepresented(
                self.shape_counts,
                SHAPES,
            ),
            "colour": self._underrepresented(
                self.colour_counts,
                COLOURS,
            ),
            "rotation": self._underrepresented(
                self.rotation_counts,
                ROTATIONS,
            ),
            "orientation": self._underrepresented(
                self.orientation_counts,
                ORIENTATIONS,
            ),
        }

        for attribute, values in under.items():

            print(
                f"{attribute:<20} "
                f"{values}"
            )

        # ----------------------------------------------------
        # Overrepresented
        # ----------------------------------------------------

        print()
        print("-" * 60)
        print("OVERREPRESENTED VALUES")
        print("-" * 60)

        over = {
            "shape": self._overrepresented(
                self.shape_counts,
                SHAPES,
            ),
            "colour": self._overrepresented(
                self.colour_counts,
                COLOURS,
            ),
            "rotation": self._overrepresented(
                self.rotation_counts,
                ROTATIONS,
            ),
            "orientation": self._overrepresented(
                self.orientation_counts,
                ORIENTATIONS,
            ),
        }

        for attribute, values in over.items():

            print(
                f"{attribute:<20} "
                f"{values}"
            )

        print()
        print("=" * 60)

        if overall >= 90:
            status = "EXCELLENT"
        elif overall >= 80:
            status = "GOOD"
        elif overall >= 70:
            status = "ACCEPTABLE"
        else:
            status = "NEEDS IMPROVEMENT"

        print(
            f"STATUS: {status}"
        )

        print("=" * 60)


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    controller = (
        AttributeDiversityController()
    )

    controller.load_bank(
        DEFAULT_BANK_PATH
    )

    controller.report()


if __name__ == "__main__":
    main()