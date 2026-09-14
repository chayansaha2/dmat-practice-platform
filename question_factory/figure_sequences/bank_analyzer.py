from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

BANK_FILE = (
    BASE_DIR
    / "data"
    / "figure_sequence_bank.jsonl"
)


# ============================================================
# BANK ANALYZER
# ============================================================

class FigureBankAnalyzer:

    """
    Analyze the generated Figure Sequence question bank.

    Checks:

        1. Total questions
        2. Difficulty distribution
        3. Pattern-family distribution
        4. Exact fingerprint duplicates
        5. Structural fingerprint duplicates
        6. Shape distribution
        7. Colour distribution
        8. Rotation distribution
        9. Orientation distribution
        10. Movement distribution
        11. Diversity score
        12. Potentially overused pattern families

    This analyzer does NOT modify the bank.
    """

    def __init__(
        self,
        bank_file: Path = BANK_FILE,
    ) -> None:

        self.bank_file = bank_file

        self.questions: List[
            Dict[str, Any]
        ] = []

        self.load_bank()

    # ========================================================
    # LOAD BANK
    # ========================================================

    def load_bank(self) -> None:

        if not self.bank_file.exists():

            raise FileNotFoundError(
                f"Bank file not found:\n"
                f"{self.bank_file}"
            )

        with self.bank_file.open(
            "r",
            encoding="utf-8",
        ) as file:

            for line_number, line in enumerate(
                file,
                start=1,
            ):

                line = line.strip()

                if not line:
                    continue

                try:

                    question = json.loads(
                        line
                    )

                except json.JSONDecodeError as error:

                    print(
                        f"WARNING: Invalid JSON "
                        f"at line {line_number}: "
                        f"{error}"
                    )

                    continue

                if not isinstance(
                    question,
                    dict,
                ):

                    print(
                        f"WARNING: Line "
                        f"{line_number} is not "
                        f"a question object."
                    )

                    continue

                self.questions.append(
                    question
                )

        print(
            f"Loaded {len(self.questions)} "
            f"questions."
        )

    # ========================================================
    # GENERIC VALUE COUNTER
    # ========================================================

    def count_field(
        self,
        field: str,
    ) -> Counter:

        counter = Counter()

        for question in self.questions:

            value = question.get(
                field,
                "unknown",
            )

            if isinstance(
                value,
                (dict, list),
            ):

                value = json.dumps(
                    value,
                    sort_keys=True,
                )

            counter[str(value)] += 1

        return counter

    # ========================================================
    # DIFFICULTY
    # ========================================================

    def difficulty_distribution(
        self,
    ) -> Counter:

        return self.count_field(
            "difficulty"
        )

    # ========================================================
    # PATTERN FAMILY
    # ========================================================

    def pattern_family_distribution(
        self,
    ) -> Counter:

        counter = Counter()

        for question in self.questions:

            family = question.get(
                "pattern_family"
            )

            if family is None:

                family = question.get(
                    "rule_family_signature",
                    "unknown",
                )

            counter[str(family)] += 1

        return counter

    # ========================================================
    # EXACT DUPLICATES
    # ========================================================

    def exact_fingerprint_analysis(
        self,
    ) -> Dict[str, Any]:

        fingerprints = []

        for question in self.questions:

            fingerprint = question.get(
                "exact_fingerprint"
            )

            if fingerprint:

                fingerprints.append(
                    fingerprint
                )

        counts = Counter(
            fingerprints
        )

        duplicates = {
            fingerprint: count
            for fingerprint, count
            in counts.items()
            if count > 1
        }

        return {
            "total_fingerprints": len(
                fingerprints
            ),
            "unique_fingerprints": len(
                set(fingerprints)
            ),
            "duplicate_groups": len(
                duplicates
            ),
            "duplicates": duplicates,
        }

    # ========================================================
    # STRUCTURAL DUPLICATES
    # ========================================================

    def structural_fingerprint_analysis(
        self,
    ) -> Dict[str, Any]:

        fingerprints = []

        for question in self.questions:

            fingerprint = question.get(
                "structural_fingerprint"
            )

            if fingerprint:

                fingerprints.append(
                    fingerprint
                )

        counts = Counter(
            fingerprints
        )

        duplicates = {
            fingerprint: count
            for fingerprint, count
            in counts.items()
            if count > 1
        }

        return {
            "total_fingerprints": len(
                fingerprints
            ),
            "unique_fingerprints": len(
                set(fingerprints)
            ),
            "duplicate_groups": len(
                duplicates
            ),
            "duplicates": duplicates,
        }

    # ========================================================
    # EXTRACT FIGURE VALUES
    # ========================================================

    def extract_figures(
        self,
        question: Dict[str, Any],
    ) -> List[Dict[str, Any]]:

        figures = []

        # ----------------------------------------------------
        # Primary sequence field
        # ----------------------------------------------------

        sequence = question.get(
            "sequence_figures"
        )

        if isinstance(
            sequence,
            list,
        ):

            for figure in sequence:

                if isinstance(
                    figure,
                    dict,
                ):

                    figures.append(
                        figure
                    )

        # ----------------------------------------------------
        # Fallback field
        # ----------------------------------------------------

        if not figures:

            sequence = question.get(
                "sequence"
            )

            if isinstance(
                sequence,
                list,
            ):

                for figure in sequence:

                    if isinstance(
                        figure,
                        dict,
                    ):

                        figures.append(
                            figure
                        )

        return figures

    # ========================================================
    # FIGURE ATTRIBUTE DISTRIBUTION
    # ========================================================

    def figure_attribute_distribution(
        self,
        attribute: str,
    ) -> Counter:

        counter = Counter()

        for question in self.questions:

            figures = self.extract_figures(
                question
            )

            for figure in figures:

                value = figure.get(
                    attribute
                )

                if value is not None:

                    counter[
                        str(value)
                    ] += 1

        return counter

    # ========================================================
    # SHAPES
    # ========================================================

    def shape_distribution(
        self,
    ) -> Counter:

        return self.figure_attribute_distribution(
            "shape"
        )

    # ========================================================
    # COLOURS
    # ========================================================

    def colour_distribution(
        self,
    ) -> Counter:

        # Support both spellings.
        counter = Counter()

        for question in self.questions:

            figures = self.extract_figures(
                question
            )

            for figure in figures:

                value = figure.get(
                    "colour"
                )

                if value is None:

                    value = figure.get(
                        "color"
                    )

                if value is not None:

                    counter[
                        str(value)
                    ] += 1

        return counter

    # ========================================================
    # ROTATION
    # ========================================================

    def rotation_distribution(
        self,
    ) -> Counter:

        return self.figure_attribute_distribution(
            "rotation"
        )

    # ========================================================
    # ORIENTATION
    # ========================================================

    def orientation_distribution(
        self,
    ) -> Counter:

        return self.figure_attribute_distribution(
            "orientation"
        )

    # ========================================================
    # POSITION
    # ========================================================

    def position_distribution(
        self,
    ) -> Counter:

        counter = Counter()

        for question in self.questions:

            figures = self.extract_figures(
                question
            )

            for figure in figures:

                x = figure.get(
                    "x"
                )

                y = figure.get(
                    "y"
                )

                if (
                    x is not None
                    and y is not None
                ):

                    counter[
                        f"({x},{y})"
                    ] += 1

        return counter

    # ========================================================
    # RULE / SIGNATURE DISTRIBUTION
    # ========================================================

    def rule_signature_distribution(
        self,
    ) -> Counter:

        counter = Counter()

        for question in self.questions:

            signature = question.get(
                "pattern_signature"
            )

            if signature is None:

                signature = question.get(
                    "rule_signature"
                )

            if signature is None:

                continue

            if isinstance(
                signature,
                (dict, list),
            ):

                signature = json.dumps(
                    signature,
                    sort_keys=True,
                )

            counter[
                str(signature)
            ] += 1

        return counter

    # ========================================================
    # OPTION COUNT
    # ========================================================

    def option_count_analysis(
        self,
    ) -> Counter:

        counter = Counter()

        for question in self.questions:

            options = question.get(
                "options",
                {},
            )

            if isinstance(
                options,
                dict,
            ):

                counter[
                    len(options)
                ] += 1

            elif isinstance(
                options,
                list,
            ):

                counter[
                    len(options)
                ] += 1

            else:

                counter[
                    "invalid"
                ] += 1

        return counter

    # ========================================================
    # MISSING METADATA
    # ========================================================

    def metadata_analysis(
        self,
    ) -> Dict[str, int]:

        required_fields = [
            "difficulty",
            "pattern_family",
            "exact_fingerprint",
            "structural_fingerprint",
            "validation_status",
            "correct_answer",
        ]

        result = {}

        for field in required_fields:

            missing = 0

            for question in self.questions:

                if (
                    field not in question
                    or question[field]
                    in (
                        None,
                        "",
                    )
                ):

                    missing += 1

            result[field] = missing

        return result

    # ========================================================
    # VALIDATION STATUS
    # ========================================================

    def validation_distribution(
        self,
    ) -> Counter:

        return self.count_field(
            "validation_status"
        )

    # ========================================================
    # FAMILY OVERUSE
    # ========================================================

    def overused_families(
        self,
        threshold: float = 0.30,
    ) -> Dict[str, Any]:

        total = len(
            self.questions
        )

        if total == 0:

            return {}

        distribution = (
            self.pattern_family_distribution()
        )

        result = {}

        for family, count in (
            distribution.items()
        ):

            percentage = (
                count / total
            )

            if percentage >= threshold:

                result[family] = {
                    "count": count,
                    "percentage": round(
                        percentage * 100,
                        2,
                    ),
                }

        return result

    # ========================================================
    # DIVERSITY SCORE
    # ========================================================

    def diversity_score(
        self,
    ) -> float:

        """
        Produce a simple 0-100 diversity score.

        This is an engineering metric, not a scientific
        measurement.

        Components:

            Pattern families
            Shapes
            Colours
            Rotations
            Orientations
            Structural fingerprints
        """

        total = len(
            self.questions
        )

        if total == 0:

            return 0.0

        family_count = len(
            self.pattern_family_distribution()
        )

        shape_count = len(
            self.shape_distribution()
        )

        colour_count = len(
            self.colour_distribution()
        )

        rotation_count = len(
            self.rotation_distribution()
        )

        orientation_count = len(
            self.orientation_distribution()
        )

        structural_count = (
            self.structural_fingerprint_analysis()
            ["unique_fingerprints"]
        )

        # ----------------------------------------------------
        # Normalize individual metrics.
        #
        # These caps are intentionally conservative.
        # ----------------------------------------------------

        family_score = min(
            family_count / 17,
            1.0,
        )

        shape_score = min(
            shape_count / 6,
            1.0,
        )

        colour_score = min(
            colour_count / 6,
            1.0,
        )

        rotation_score = min(
            rotation_count / 8,
            1.0,
        )

        orientation_score = min(
            orientation_count / 4,
            1.0,
        )

        structural_score = min(
            structural_count / total,
            1.0,
        )

        score = (
            family_score * 25
            + shape_score * 15
            + colour_score * 15
            + rotation_score * 10
            + orientation_score * 10
            + structural_score * 25
        )

        return round(
            score,
            2,
        )

    # ========================================================
    # COMPLETE REPORT
    # ========================================================

    def report(
        self,
    ) -> None:

        total = len(
            self.questions
        )

        print("\n" + "=" * 60)
        print(
            "dMAT FIGURE SEQUENCE BANK ANALYZER"
        )
        print("=" * 60)

        print(
            f"\nBank file:"
        )

        print(
            self.bank_file
        )

        print(
            f"\nTotal questions: {total}"
        )

        # ----------------------------------------------------
        # Difficulty
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("DIFFICULTY DISTRIBUTION")
        print("-" * 60)

        for difficulty, count in (
            self.difficulty_distribution().items()
        ):

            percentage = (
                count / total * 100
                if total
                else 0
            )

            print(
                f"{difficulty:10} "
                f"{count:5} "
                f"({percentage:.2f}%)"
            )

        # ----------------------------------------------------
        # Pattern families
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("PATTERN FAMILY DISTRIBUTION")
        print("-" * 60)

        for family, count in (
            self.pattern_family_distribution()
            .most_common()
        ):

            print(
                f"{family}: {count}"
            )

        # ----------------------------------------------------
        # Exact fingerprints
        # ----------------------------------------------------

        exact = (
            self.exact_fingerprint_analysis()
        )

        print("\n" + "-" * 60)
        print("EXACT DUPLICATE ANALYSIS")
        print("-" * 60)

        print(
            f"Total fingerprints: "
            f"{exact['total_fingerprints']}"
        )

        print(
            f"Unique fingerprints: "
            f"{exact['unique_fingerprints']}"
        )

        print(
            f"Duplicate groups: "
            f"{exact['duplicate_groups']}"
        )

        # ----------------------------------------------------
        # Structural fingerprints
        # ----------------------------------------------------

        structural = (
            self.structural_fingerprint_analysis()
        )

        print("\n" + "-" * 60)
        print("STRUCTURAL DUPLICATE ANALYSIS")
        print("-" * 60)

        print(
            f"Total fingerprints: "
            f"{structural['total_fingerprints']}"
        )

        print(
            f"Unique fingerprints: "
            f"{structural['unique_fingerprints']}"
        )

        print(
            f"Duplicate groups: "
            f"{structural['duplicate_groups']}"
        )

        # ----------------------------------------------------
        # Shapes
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("SHAPE DISTRIBUTION")
        print("-" * 60)

        for value, count in (
            self.shape_distribution()
            .most_common()
        ):

            print(
                f"{value}: {count}"
            )

        # ----------------------------------------------------
        # Colours
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("COLOUR DISTRIBUTION")
        print("-" * 60)

        for value, count in (
            self.colour_distribution()
            .most_common()
        ):

            print(
                f"{value}: {count}"
            )

        # ----------------------------------------------------
        # Rotation
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("ROTATION DISTRIBUTION")
        print("-" * 60)

        for value, count in (
            self.rotation_distribution()
            .most_common()
        ):

            print(
                f"{value}: {count}"
            )

        # ----------------------------------------------------
        # Orientation
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("ORIENTATION DISTRIBUTION")
        print("-" * 60)

        for value, count in (
            self.orientation_distribution()
            .most_common()
        ):

            print(
                f"{value}: {count}"
            )

        # ----------------------------------------------------
        # Position
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("POSITION DISTRIBUTION")
        print("-" * 60)

        for value, count in (
            self.position_distribution()
            .most_common(15)
        ):

            print(
                f"{value}: {count}"
            )

        # ----------------------------------------------------
        # Options
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("OPTION COUNT")
        print("-" * 60)

        for value, count in (
            self.option_count_analysis()
            .items()
        ):

            print(
                f"{value} options: {count}"
            )

        # ----------------------------------------------------
        # Validation
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("VALIDATION STATUS")
        print("-" * 60)

        for value, count in (
            self.validation_distribution()
            .items()
        ):

            print(
                f"{value}: {count}"
            )

        # ----------------------------------------------------
        # Missing metadata
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("MISSING METADATA")
        print("-" * 60)

        for field, count in (
            self.metadata_analysis().items()
        ):

            print(
                f"{field}: {count}"
            )

        # ----------------------------------------------------
        # Overused families
        # ----------------------------------------------------

        print("\n" + "-" * 60)
        print("POTENTIALLY OVERUSED FAMILIES")
        print("-" * 60)

        overused = (
            self.overused_families()
        )

        if overused:

            for family, data in (
                overused.items()
            ):

                print(
                    f"{family}: "
                    f"{data['count']} "
                    f"({data['percentage']}%)"
                )

        else:

            print(
                "No family exceeds 30%."
            )

        # ----------------------------------------------------
        # Diversity score
        # ----------------------------------------------------

        score = self.diversity_score()

        print("\n" + "=" * 60)
        print(
            f"DIVERSITY SCORE: {score}/100"
        )
        print("=" * 60)

        if score >= 80:

            print(
                "STATUS: EXCELLENT"
            )

        elif score >= 65:

            print(
                "STATUS: GOOD"
            )

        elif score >= 50:

            print(
                "STATUS: NEEDS IMPROVEMENT"
            )

        else:

            print(
                "STATUS: LOW DIVERSITY"
            )

        print("\n" + "=" * 60)
        print(
            "BANK ANALYSIS COMPLETE"
        )
        print("=" * 60)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    analyzer = FigureBankAnalyzer()

    analyzer.report()