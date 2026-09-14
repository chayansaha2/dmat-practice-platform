from __future__ import annotations

from collections import Counter
from typing import Dict, List


# ============================================================
# PATTERN FAMILIES
# ============================================================

EASY_FAMILIES = [
    "horizontal_movement",
    "vertical_movement",
    "diagonal_movement",
    "rotation",
    "colour_cycle",
    "shape_cycle",
    "orientation_cycle",
]

MEDIUM_FAMILIES = [
    "movement_rotation",
    "movement_colour",
    "rotation_colour",
    "movement_shape",
    "rotation_shape",
    "boundary_bounce",
]

HARD_FAMILIES = [
    "movement_rotation_colour",
    "movement_rotation_shape",
    "rotation_colour_shape",
    "full_combination",
]


ALL_FAMILIES = (
    EASY_FAMILIES
    + MEDIUM_FAMILIES
    + HARD_FAMILIES
)


# ============================================================
# DIVERSITY CONTROLLER
# ============================================================

class DiversityController:

    """
    Controls pattern-family distribution.

    Instead of generating completely randomly, the controller
    creates a balanced queue of required pattern families.

    Example:

        Easy target = 14

        Each of the 7 Easy families gets 2 questions.

    This prevents the question bank from accidentally becoming:

        horizontal_movement = 50%
        rotation            = 30%
        everything else     = 20%

    The controller itself does NOT generate questions.

    It only decides which pattern family should be generated
    next.

    The actual generation remains inside PatternFactory.
    """

    # ========================================================
    # INITIALIZATION
    # ========================================================

    def __init__(
        self,
        targets: Dict[str, int] | None = None,
    ) -> None:

        self.targets = targets or {}

        self.generated = Counter()

        self._validate_targets()

    # ========================================================
    # VALIDATE TARGETS
    # ========================================================

    def _validate_targets(self) -> None:

        for difficulty in (
            "easy",
            "medium",
            "hard",
        ):

            target = self.targets.get(
                difficulty,
                0,
            )

            if not isinstance(
                target,
                int,
            ):

                raise TypeError(
                    f"{difficulty} target "
                    f"must be an integer."
                )

            if target < 0:

                raise ValueError(
                    f"{difficulty} target "
                    f"cannot be negative."
                )

    # ========================================================
    # GET FAMILIES FOR DIFFICULTY
    # ========================================================

    @staticmethod
    def families_for(
        difficulty: str,
    ) -> List[str]:

        if difficulty == "easy":

            return EASY_FAMILIES.copy()

        if difficulty == "medium":

            return MEDIUM_FAMILIES.copy()

        if difficulty == "hard":

            return HARD_FAMILIES.copy()

        raise ValueError(
            "Difficulty must be "
            "'easy', 'medium', or 'hard'."
        )

    # ========================================================
    # CALCULATE FAMILY QUOTAS
    # ========================================================

    def family_quotas(
        self,
        difficulty: str,
    ) -> Dict[str, int]:

        """
        Distribute the difficulty target as evenly as
        possible across all families belonging to that
        difficulty.

        Example:

            10 Easy questions
            7 Easy families

        becomes approximately:

            family 1 = 2
            family 2 = 2
            family 3 = 2
            family 4 = 1
            family 5 = 1
            family 6 = 1
            family 7 = 1

        Total = 10
        """

        families = self.families_for(
            difficulty
        )

        target = self.targets.get(
            difficulty,
            0,
        )

        if not families:

            return {}

        base = (
            target
            // len(families)
        )

        remainder = (
            target
            % len(families)
        )

        quotas = {}

        for index, family in enumerate(
            families
        ):

            quotas[family] = (
                base
                + (
                    1
                    if index < remainder
                    else 0
                )
            )

        return quotas

    # ========================================================
    # TOTAL TARGET FOR FAMILY
    # ========================================================

    def family_target(
        self,
        family: str,
    ) -> int:

        if family in EASY_FAMILIES:

            difficulty = "easy"

        elif family in MEDIUM_FAMILIES:

            difficulty = "medium"

        elif family in HARD_FAMILIES:

            difficulty = "hard"

        else:

            raise ValueError(
                f"Unknown pattern family: "
                f"{family}"
            )

        quotas = self.family_quotas(
            difficulty
        )

        return quotas.get(
            family,
            0,
        )

    # ========================================================
    # FAMILY DIFFICULTY
    # ========================================================

    @staticmethod
    def family_difficulty(
        family: str,
    ) -> str:

        if family in EASY_FAMILIES:

            return "easy"

        if family in MEDIUM_FAMILIES:

            return "medium"

        if family in HARD_FAMILIES:

            return "hard"

        raise ValueError(
            f"Unknown pattern family: "
            f"{family}"
        )

    # ========================================================
    # REGISTER GENERATED QUESTION
    # ========================================================

    def register(
        self,
        family: str,
    ) -> None:

        if family not in ALL_FAMILIES:

            raise ValueError(
                f"Unknown pattern family: "
                f"{family}"
            )

        self.generated[
            family
        ] += 1

    # ========================================================
    # REMAINING FOR FAMILY
    # ========================================================

    def remaining_for_family(
        self,
        family: str,
    ) -> int:

        target = self.family_target(
            family
        )

        current = self.generated.get(
            family,
            0,
        )

        return max(
            target - current,
            0,
        )

    # ========================================================
    # REMAINING FAMILIES
    # ========================================================

    def remaining_families(
        self,
        difficulty: str,
    ) -> List[str]:

        families = self.families_for(
            difficulty
        )

        return [
            family
            for family in families
            if self.remaining_for_family(
                family
            ) > 0
        ]

    # ========================================================
    # SELECT NEXT FAMILY
    # ========================================================

    def next_family(
        self,
        difficulty: str,
    ) -> str | None:

        """
        Select the least-used family that still has quota.

        This provides deterministic balancing.

        If multiple families have the same count,
        the first family in the predefined order wins.
        """

        candidates = (
            self.remaining_families(
                difficulty
            )
        )

        if not candidates:

            return None

        candidates.sort(
            key=lambda family: (
                self.generated.get(
                    family,
                    0,
                ),
                family,
            )
        )

        return candidates[0]

    # ========================================================
    # NEXT FAMILY SEQUENCE
    # ========================================================

    def build_generation_plan(
        self,
        difficulty: str,
    ) -> List[str]:

        """
        Build the complete family generation plan.

        Example for 10 Easy questions:

            [
                horizontal_movement,
                vertical_movement,
                diagonal_movement,
                rotation,
                colour_cycle,
                shape_cycle,
                orientation_cycle,
                horizontal_movement,
                vertical_movement,
                diagonal_movement,
            ]

        The distribution remains balanced.
        """

        quotas = self.family_quotas(
            difficulty
        )

        plan = []

        for family in (
            self.families_for(
                difficulty
            )
        ):

            count = quotas.get(
                family,
                0,
            )

            for _ in range(count):

                plan.append(
                    family
                )

        return plan

    # ========================================================
    # COMPLETE GENERATION PLAN
    # ========================================================

    def build_full_plan(self) -> List[str]:

        plan = []

        for difficulty in (
            "easy",
            "medium",
            "hard",
        ):

            plan.extend(
                self.build_generation_plan(
                    difficulty
                )
            )

        return plan

    # ========================================================
    # DIFFICULTY SUMMARY
    # ========================================================

    def difficulty_summary(
        self,
        difficulty: str,
    ) -> Dict[str, Dict[str, int]]:

        quotas = self.family_quotas(
            difficulty
        )

        summary = {}

        for family in (
            self.families_for(
                difficulty
            )
        ):

            summary[family] = {
                "target": quotas.get(
                    family,
                    0,
                ),
                "generated": self.generated.get(
                    family,
                    0,
                ),
                "remaining": self.remaining_for_family(
                    family
                ),
            }

        return summary

    # ========================================================
    # COMPLETE SUMMARY
    # ========================================================

    def summary(
        self,
    ) -> Dict[str, Dict[str, Dict[str, int]]]:

        return {
            "easy": self.difficulty_summary(
                "easy"
            ),
            "medium": self.difficulty_summary(
                "medium"
            ),
            "hard": self.difficulty_summary(
                "hard"
            ),
        }

    # ========================================================
    # IS COMPLETE?
    # ========================================================

    def is_complete(
        self,
    ) -> bool:

        for difficulty in (
            "easy",
            "medium",
            "hard",
        ):

            if self.remaining_families(
                difficulty
            ):

                return False

        return True

    # ========================================================
    # TOTAL GENERATED
    # ========================================================

    def total_generated(
        self,
    ) -> int:

        return sum(
            self.generated.values()
        )

    # ========================================================
    # TOTAL TARGET
    # ========================================================

    def total_target(
        self,
    ) -> int:

        return sum(
            self.targets.values()
        )

    # ========================================================
    # REPORT
    # ========================================================

    def report(self) -> None:

        print("\n" + "=" * 60)
        print(
            "dMAT DIVERSITY CONTROLLER"
        )
        print("=" * 60)

        print(
            f"\nTotal target: "
            f"{self.total_target()}"
        )

        print(
            f"Total generated: "
            f"{self.total_generated()}"
        )

        for difficulty in (
            "easy",
            "medium",
            "hard",
        ):

            print(
                "\n" + "-" * 60
            )

            print(
                f"{difficulty.upper()} FAMILY QUOTAS"
            )

            print(
                "-" * 60
            )

            summary = (
                self.difficulty_summary(
                    difficulty
                )
            )

            for family, data in (
                summary.items()
            ):

                print(
                    f"{family:30} "
                    f"target={data['target']:3} "
                    f"generated={data['generated']:3} "
                    f"remaining={data['remaining']:3}"
                )

        print("\n" + "=" * 60)

        if self.is_complete():

            print(
                "STATUS: COMPLETE"
            )

        else:

            print(
                "STATUS: GENERATION PENDING"
            )

        print("=" * 60)


# ============================================================
# SMALL TEST
# ============================================================

def run_small_test() -> None:

    print("=" * 60)
    print(
        "DIVERSITY CONTROLLER TEST"
    )
    print("=" * 60)

    # --------------------------------------------------------
    # Test target:
    #
    # Easy   = 14
    # Medium = 12
    # Hard   = 8
    #
    # Total = 34
    # --------------------------------------------------------

    controller = DiversityController(
        {
            "easy": 14,
            "medium": 12,
            "hard": 8,
        }
    )

    # --------------------------------------------------------
    # Show quotas
    # --------------------------------------------------------

    controller.report()

    # --------------------------------------------------------
    # Show Easy generation plan
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print(
        "EASY GENERATION PLAN"
    )
    print("=" * 60)

    easy_plan = (
        controller.build_generation_plan(
            "easy"
        )
    )

    for index, family in enumerate(
        easy_plan,
        start=1,
    ):

        print(
            f"{index:2}. {family}"
        )

    # --------------------------------------------------------
    # Simulate generation
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print(
        "SIMULATED GENERATION"
    )
    print("=" * 60)

    for family in easy_plan:

        controller.register(
            family
        )

    for family in (
        controller.build_generation_plan(
            "medium"
        )
    ):

        controller.register(
            family
        )

    for family in (
        controller.build_generation_plan(
            "hard"
        )
    ):

        controller.register(
            family
        )

    # --------------------------------------------------------
    # Final report
    # --------------------------------------------------------

    controller.report()

    # --------------------------------------------------------
    # Assertions
    # --------------------------------------------------------

    assert (
        controller.total_generated()
        == 34
    )

    assert (
        controller.total_target()
        == 34
    )

    assert (
        controller.is_complete()
        is True
    )

    print("\n" + "=" * 60)
    print(
        "DIVERSITY CONTROLLER TEST PASSED"
    )
    print("=" * 60)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    run_small_test()