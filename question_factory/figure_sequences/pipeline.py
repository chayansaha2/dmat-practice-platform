from __future__ import annotations

import sys
from pathlib import Path
from collections import Counter
from typing import Any, Dict, List, Tuple


# ============================================================
# IMPORT SUPPORT
# ============================================================

# Allows pattern_factory.py and generator.py to be imported
# correctly when this file is executed from the repository root.

CURRENT_DIR = Path(__file__).resolve().parent

if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))


from generator import (
    validate_figure_question,
    register_pattern,
)

from pattern_factory import (
    PatternFactory,
    PatternDefinition,
)

from uniqueness import (
    UniquenessEngine,
)


# ============================================================
# PIPELINE RESULT
# ============================================================

class PipelineResult:

    def __init__(self) -> None:

        self.generated = 0
        self.accepted = 0
        self.rejected = 0

        self.validation_rejected = 0
        self.uniqueness_rejected = 0
        self.generation_errors = 0

        self.questions: List[
            Dict[str, Any]
        ] = []

        self.rejection_reasons: Counter = Counter()

        self.family_counts: Counter = Counter()

        self.difficulty_counts: Counter = Counter()

    # ========================================================
    # RECORD ACCEPTED
    # ========================================================

    def record_accepted(
        self,
        question: Dict[str, Any],
    ) -> None:

        self.accepted += 1

        self.questions.append(
            question
        )

        family = question.get(
            "rule_family_signature",
            "unknown",
        )

        difficulty = question.get(
            "difficulty",
            "unknown",
        )

        self.family_counts[
            str(family)
        ] += 1

        self.difficulty_counts[
            difficulty
        ] += 1

    # ========================================================
    # RECORD REJECTION
    # ========================================================

    def record_rejection(
        self,
        reasons: List[str],
    ) -> None:

        self.rejected += 1

        for reason in reasons:

            self.rejection_reasons[
                reason
            ] += 1

    # ========================================================
    # REPORT
    # ========================================================

    def report(self) -> None:

        print("\n" + "=" * 60)
        print("PIPELINE RESULTS")
        print("=" * 60)

        print(
            f"Generated:            {self.generated}"
        )

        print(
            f"Accepted:             {self.accepted}"
        )

        print(
            f"Rejected:             {self.rejected}"
        )

        print(
            f"Validation rejected:  "
            f"{self.validation_rejected}"
        )

        print(
            f"Uniqueness rejected:  "
            f"{self.uniqueness_rejected}"
        )

        print(
            f"Generation errors:    "
            f"{self.generation_errors}"
        )

        if self.generated > 0:

            acceptance_rate = (
                self.accepted
                / self.generated
                * 100
            )

            rejection_rate = (
                self.rejected
                / self.generated
                * 100
            )

            print(
                f"Acceptance rate:      "
                f"{acceptance_rate:.2f}%"
            )

            print(
                f"Rejection rate:       "
                f"{rejection_rate:.2f}%"
            )

        print("\nRejection Reasons:")

        if self.rejection_reasons:

            for reason, count in (
                self.rejection_reasons.most_common()
            ):

                print(
                    f"  {reason}: {count}"
                )

        else:

            print("  None")

        print("\nDifficulty Distribution:")

        for difficulty, count in (
            self.difficulty_counts.items()
        ):

            print(
                f"  {difficulty}: {count}"
            )

        print("\nPattern Family Distribution:")

        for family, count in (
            self.family_counts.items()
        ):

            print(
                f"  {family}: {count}"
            )


# ============================================================
# QUESTION PIPELINE
# ============================================================

class FigureQuestionPipeline:

    """
    Complete Figure Sequence question pipeline.

    Flow:

        Pattern Factory
              ↓
        Generate Question
              ↓
        Basic Validation
              ↓
        Uniqueness Engine
              ↓
        Register Pattern
              ↓
        Verified Question
    """

    def __init__(
        self,
        seed: int | None = None,
    ) -> None:

        self.factory = PatternFactory(
            seed=seed
        )

        self.uniqueness = (
            UniquenessEngine()
        )

        self.result = PipelineResult()

    # ========================================================
    # CREATE ONE QUESTION
    # ========================================================

    def _generate_one_with_pattern(
        self,
        pattern: PatternDefinition,
        difficulty: str,
    ) -> Tuple[
        bool,
        Dict[str, Any] | None,
        List[str],
    ]:
        """
        Run the complete validation pipeline for one
        already-selected pattern.

        Pattern selection is intentionally separated from
        question generation so the DiversityController can
        request a specific pattern family later.
        """

        # ----------------------------------------------------
        # 1. Generate question
        # ----------------------------------------------------

        try:

            from generator import (
                build_complete_figure_question
            )

            question = (
                build_complete_figure_question(
                    start_figure=(
                        pattern.start_figure
                    ),
                    rules=pattern.rules,
                    difficulty=(
                        pattern.difficulty
                    ),
                    sequence_length=(
                        pattern.sequence_length
                    ),
                )
            )

        except Exception as error:

            self.result.generation_errors += 1

            reason = [
                f"generator_error: {error}"
            ]

            self.result.record_rejection(
                reason
            )

            return (
                False,
                None,
                reason,
            )

        # ----------------------------------------------------
        # 2. Basic validation
        # ----------------------------------------------------

        valid, validation_errors = (
            validate_figure_question(
                question
            )
        )

        if not valid:

            self.result.validation_rejected += 1

            self.result.record_rejection(
                validation_errors
            )

            return (
                False,
                question,
                validation_errors,
            )

        # ----------------------------------------------------
        # 3. Uniqueness check
        # ----------------------------------------------------

        sequence = question[
            "sequence_figures"
        ]

        answer = question[
            "answer_figure"
        ]

        unique, uniqueness_reasons = (
            self.uniqueness.is_unique(
                sequence=sequence,
                answer=answer,
                rules=pattern.rules,
                difficulty=difficulty,
                reject_same_rule=False,
            )
        )

        if not unique:

            self.result.uniqueness_rejected += 1

            self.result.record_rejection(
                uniqueness_reasons
            )

            return (
                False,
                question,
                uniqueness_reasons,
            )

        # ----------------------------------------------------
        # 4. Register in uniqueness engine
        # ----------------------------------------------------

        hashes = self.uniqueness.register(
            sequence=sequence,
            answer=answer,
            rules=pattern.rules,
            difficulty=difficulty,
        )

        # ----------------------------------------------------
        # 5. Register in old generator registry too
        #
        # This keeps generator.py's existing uniqueness
        # system synchronized with the new engine.
        # ----------------------------------------------------

        register_pattern(
            sequence,
            answer,
        )

        # ----------------------------------------------------
        # 6. Attach metadata
        # ----------------------------------------------------

        question[
            "validation_status"
        ] = "verified"

        question[
            "pattern_family"
        ] = pattern.family

        question[
            "pattern_signature"
        ] = pattern.signature()

        question[
            "exact_fingerprint"
        ] = hashes[
            "exact_hash"
        ]

        question[
            "structural_fingerprint"
        ] = hashes[
            "structural_hash"
        ]

        # ----------------------------------------------------
        # 7. Accept
        # ----------------------------------------------------

        self.result.record_accepted(
            question
        )

        return (
            True,
            question,
            [],
        )

    # ========================================================
    # CREATE ONE RANDOM QUESTION
    # ========================================================

    def generate_from_family_plan(
        self,
        family_plan: List[Tuple[str, str]],
    ) -> List[Dict[str, Any]]:
        """
        Generate verified questions according to an explicit
        DiversityController-style family plan.

        Each item in family_plan is:
            (family, difficulty)

        The plan is executed in order. A requested family may be
        retried when validation or uniqueness rejects a candidate,
        but the accepted question is always generated from the
        requested family.

        This is the production bridge between DiversityController
        and the Figure Question Pipeline.
        """

        questions: List[Dict[str, Any]] = []

        for family, difficulty in family_plan:

            valid, question, reasons = (
                self.generate_one_for_family(
                    family=family,
                    difficulty=difficulty,
                )
            )

            if valid and question is not None:
                questions.append(question)
            else:
                # Keep the plan deterministic: retry the same family
                # rather than silently replacing it with a random family.
                retry_limit = 20
                accepted = False

                for _ in range(retry_limit):
                    valid, question, reasons = (
                        self.generate_one_for_family(
                            family=family,
                            difficulty=difficulty,
                        )
                    )

                    if valid and question is not None:
                        questions.append(question)
                        accepted = True
                        break

                if not accepted:
                    raise RuntimeError(
                        "Could not generate a verified question "
                        f"for planned family '{family}' "
                        f"at difficulty '{difficulty}'. "
                        f"Last rejection reasons: {reasons}"
                    )

        return questions

    # ========================================================
    # BALANCED FAMILY PLAN
    # ========================================================

    @staticmethod
    def build_balanced_family_plan() -> List[Tuple[str, str]]:
        """
        Build the initial balanced Figure Sequence plan.

        Easy:
            7 families × 2 = 14

        Medium:
            6 families × 2 = 12

        Hard:
            4 families × 2 = 8

        Total = 34 questions.

        This mirrors the DiversityController's tested quota design.
        """

        easy_families = [
            "horizontal_movement",
            "vertical_movement",
            "diagonal_movement",
            "rotation",
            "colour_cycle",
            "shape_cycle",
            "orientation_cycle",
        ]

        medium_families = [
            "movement_rotation",
            "movement_colour",
            "rotation_colour",
            "movement_shape",
            "rotation_shape",
            "boundary_bounce",
        ]

        hard_families = [
            "movement_rotation_colour",
            "movement_rotation_shape",
            "rotation_colour_shape",
            "full_combination",
        ]

        plan: List[Tuple[str, str]] = []

        for family in easy_families:
            plan.extend([
                (family, "easy"),
                (family, "easy"),
            ])

        for family in medium_families:
            plan.extend([
                (family, "medium"),
                (family, "medium"),
            ])

        for family in hard_families:
            plan.extend([
                (family, "hard"),
                (family, "hard"),
            ])

        return plan

    # ========================================================
    # DIVERSITY PLAN TEST
    # ========================================================

    def generate_one(
        self,
        difficulty: str,
    ) -> Tuple[
        bool,
        Dict[str, Any] | None,
        List[str],
    ]:
        """
        Generate one question using a random pattern family.

        This preserves the original pipeline behavior and is
        useful for general random testing.
        """

        self.result.generated += 1

        # ----------------------------------------------------
        # 1. Create random pattern
        # ----------------------------------------------------

        try:

            pattern = (
                self.factory.random_pattern(
                    difficulty
                )
            )

        except Exception as error:

            self.result.generation_errors += 1

            reason = [
                f"pattern_factory_error: {error}"
            ]

            self.result.record_rejection(
                reason
            )

            return (
                False,
                None,
                reason,
            )

        # ----------------------------------------------------
        # 2. Run common generation/validation pipeline
        # ----------------------------------------------------

        return self._generate_one_with_pattern(
            pattern=pattern,
            difficulty=difficulty,
        )

    # ========================================================
    # CREATE ONE SPECIFIC FAMILY QUESTION
    # ========================================================

    def generate_one_for_family(
        self,
        family: str,
        difficulty: str | None = None,
    ) -> Tuple[
        bool,
        Dict[str, Any] | None,
        List[str],
    ]:
        """
        Generate one question from an explicitly requested
        pattern family.

        This is the bridge to DiversityController.

        Example:

            pipeline.generate_one_for_family(
                "horizontal_movement",
                "easy",
            )

        If difficulty is omitted, PatternFactory determines
        the difficulty from the family.
        """

        self.result.generated += 1

        # ----------------------------------------------------
        # 1. Create requested pattern family
        # ----------------------------------------------------

        try:

            pattern = (
                self.factory.generate_family(
                    family=family,
                    difficulty=difficulty,
                )
            )

        except Exception as error:

            self.result.generation_errors += 1

            reason = [
                f"pattern_factory_error: {error}"
            ]

            self.result.record_rejection(
                reason
            )

            return (
                False,
                None,
                reason,
            )

        # ----------------------------------------------------
        # 2. Resolve actual difficulty from pattern
        # ----------------------------------------------------

        actual_difficulty = (
            pattern.difficulty
        )

        # ----------------------------------------------------
        # 3. Run common generation/validation pipeline
        # ----------------------------------------------------

        return self._generate_one_with_pattern(
            pattern=pattern,
            difficulty=actual_difficulty,
        )

    # ========================================================
    # GENERATE UNTIL TARGET
    # ========================================================

    def generate_target(
        self,
        target: int,
        difficulty: str,
        max_attempts: int | None = None,
    ) -> List[Dict[str, Any]]:

        if target <= 0:

            raise ValueError(
                "Target must be greater than zero."
            )

        if difficulty not in (
            "easy",
            "medium",
            "hard",
        ):

            raise ValueError(
                "Difficulty must be "
                "'easy', 'medium', or 'hard'."
            )

        if max_attempts is None:

            max_attempts = max(
                target * 10,
                100,
            )

        accepted = []

        attempts = 0

        while (
            len(accepted) < target
            and attempts < max_attempts
        ):

            attempts += 1

            valid, question, _ = (
                self.generate_one(
                    difficulty
                )
            )

            if valid and question is not None:

                accepted.append(
                    question
                )

                if (
                    len(accepted) % 10 == 0
                    or
                    len(accepted) == target
                ):

                    print(
                        f"[{difficulty.upper()}] "
                        f"{len(accepted)}/{target} "
                        f"verified"
                    )

        if len(accepted) < target:

            raise RuntimeError(
                f"Could only generate "
                f"{len(accepted)} verified "
                f"{difficulty} questions "
                f"after {attempts} attempts."
            )

        return accepted

    # ========================================================
    # GENERATE MIXED
    # ========================================================

    def generate_mixed(
        self,
        easy: int,
        medium: int,
        hard: int,
    ) -> List[Dict[str, Any]]:

        all_questions = []

        targets = {
            "easy": easy,
            "medium": medium,
            "hard": hard,
        }

        for difficulty, target in (
            targets.items()
        ):

            if target <= 0:
                continue

            print(
                "\n" + "-" * 60
            )

            print(
                f"Generating {target} "
                f"{difficulty.upper()} questions"
            )

            questions = (
                self.generate_target(
                    target=target,
                    difficulty=difficulty,
                )
            )

            all_questions.extend(
                questions
            )

        return all_questions

    # ========================================================
    # STATISTICS
    # ========================================================

    def stats(self) -> Dict[str, Any]:

        return {
            "pipeline": {
                "generated": (
                    self.result.generated
                ),
                "accepted": (
                    self.result.accepted
                ),
                "rejected": (
                    self.result.rejected
                ),
                "validation_rejected": (
                    self.result.validation_rejected
                ),
                "uniqueness_rejected": (
                    self.result.uniqueness_rejected
                ),
                "generation_errors": (
                    self.result.generation_errors
                ),
            },
            "uniqueness": (
                self.uniqueness.stats()
            ),
        }


# ============================================================
# DIRECT FAMILY PIPELINE TEST
# ============================================================

def run_diversity_plan_test() -> None:
    """
    Verify that the pipeline can execute a balanced family plan
    and preserve every requested family/difficulty pair.
    """

    print("=" * 60)
    print("dMAT DIVERSITY PLAN PIPELINE TEST")
    print("=" * 60)

    pipeline = FigureQuestionPipeline(
        seed=24680
    )

    plan = pipeline.build_balanced_family_plan()

    assert len(plan) == 34, (
        f"Expected 34 planned questions, got {len(plan)}"
    )

    questions = pipeline.generate_from_family_plan(plan)

    assert len(questions) == 34, (
        f"Expected 34 verified questions, got {len(questions)}"
    )

    # Verify exact family/difficulty quotas from the generated metadata.
    counts = {}

    for question in questions:
        # FigureQuestionPipeline stores these fields at the top level.
        # Do not read them from question["metadata"], because that
        # metadata object is not guaranteed to contain them.
        family = question.get("pattern_family")
        difficulty = question.get("difficulty")

        key = (family, difficulty)
        counts[key] = counts.get(key, 0) + 1

    for family, difficulty in plan:
        assert counts.get((family, difficulty), 0) == 2, (
            f"Quota mismatch for {family}/{difficulty}: "
            f"expected 2, got {counts.get((family, difficulty), 0)}"
        )

    # Verify exact and structural uniqueness.
    fingerprints = [
        question["exact_fingerprint"]
        for question in questions
    ]

    assert len(fingerprints) == len(set(fingerprints)), (
        "Duplicate exact fingerprints found."
    )

    structural = [
        question["structural_fingerprint"]
        for question in questions
    ]

    assert len(structural) == len(set(structural)), (
        "Duplicate structural fingerprints found."
    )

    print("Planned questions:       34")
    print("Verified questions:      34")
    print("Easy family quotas:      14/14")
    print("Medium family quotas:    12/12")
    print("Hard family quotas:       8/8")
    print("Unique exact patterns:   34")
    print("Unique structural:       34")
    print("DIVERSITY PLAN TEST PASSED")
    print("=" * 60)


def run_direct_family_test() -> None:
    """
    Verify that the pipeline can generate questions from
    explicitly requested pattern families.
    """

    print("=" * 60)
    print("dMAT DIRECT FAMILY PIPELINE TEST")
    print("=" * 60)

    pipeline = FigureQuestionPipeline(
        seed=54321
    )

    test_cases = [
        ("horizontal_movement", "easy"),
        ("rotation", "easy"),
        ("movement_rotation", "medium"),
        ("boundary_bounce", "medium"),
        ("movement_rotation_colour", "hard"),
        ("full_combination", "hard"),
    ]

    accepted = 0

    for family, difficulty in test_cases:

        valid, question, reasons = (
            pipeline.generate_one_for_family(
                family=family,
                difficulty=difficulty,
            )
        )

        if not valid or question is None:

            print(
                f"FAILED: {family} | "
                f"{difficulty} | "
                f"{reasons}"
            )

            raise AssertionError(
                f"Could not generate valid "
                f"question for family: {family}"
            )

        assert (
            question.get("pattern_family")
            == family
        )

        assert (
            question.get("difficulty")
            == difficulty
        )

        assert (
            question.get("validation_status")
            == "verified"
        )

        assert len(
            question.get("options", {})
        ) == 4

        print(
            f"Requested: {family:<32} | "
            f"Generated: "
            f"{question.get('pattern_family'):<32} | "
            f"Difficulty: "
            f"{question.get('difficulty')}"
        )

        accepted += 1

    assert accepted == len(test_cases)

    print()
    print("=" * 60)
    print("DIRECT FAMILY PIPELINE TEST PASSED")
    print("=" * 60)


# ============================================================
# SMALL 100-QUESTION TEST
# ============================================================

def run_100_question_test() -> None:

    print("=" * 60)
    print("dMAT FIGURE QUESTION PIPELINE")
    print("100 QUESTION INTEGRATION TEST")
    print("=" * 60)

    pipeline = FigureQuestionPipeline(
        seed=12345
    )

    # --------------------------------------------------------
    # 100 total:
    #
    # 40 Easy
    # 35 Medium
    # 25 Hard
    # --------------------------------------------------------

    questions = pipeline.generate_mixed(
        easy=40,
        medium=35,
        hard=25,
    )

    # --------------------------------------------------------
    # Verify final count
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("FINAL VERIFICATION")
    print("=" * 60)

    print(
        f"Total verified questions: "
        f"{len(questions)}"
    )

    # --------------------------------------------------------
    # Check IDs / fingerprints
    # --------------------------------------------------------

    exact_hashes = [
        question[
            "exact_fingerprint"
        ]
        for question in questions
    ]

    structural_hashes = [
        question[
            "structural_fingerprint"
        ]
        for question in questions
    ]

    print(
        f"Unique exact fingerprints: "
        f"{len(set(exact_hashes))}"
    )

    print(
        f"Unique structural fingerprints: "
        f"{len(set(structural_hashes))}"
    )

    # --------------------------------------------------------
    # Final assertions
    # --------------------------------------------------------

    assert len(questions) == 100

    assert (
        len(set(exact_hashes))
        == 100
    )

    assert (
        len(set(structural_hashes))
        == 100
    )

    # --------------------------------------------------------
    # Check every question is verified
    # --------------------------------------------------------

    unverified = [
        question
        for question in questions
        if question.get(
            "validation_status"
        ) != "verified"
    ]

    print(
        f"Unverified questions: "
        f"{len(unverified)}"
    )

    assert len(unverified) == 0

    # --------------------------------------------------------
    # Check answer options
    # --------------------------------------------------------

    invalid_options = 0

    for question in questions:

        options = question.get(
            "options",
            {}
        )

        if len(options) != 4:

            invalid_options += 1

    print(
        f"Questions with invalid option count: "
        f"{invalid_options}"
    )

    assert invalid_options == 0

    # --------------------------------------------------------
    # Report
    # --------------------------------------------------------

    pipeline.result.report()

    print("\n" + "=" * 60)
    print(
        "100 QUESTION INTEGRATION TEST PASSED"
    )
    print("=" * 60)


# ============================================================
# SAMPLE QUESTION DISPLAY
# ============================================================

def print_sample_question(
    question: Dict[str, Any],
) -> None:

    print("\n" + "=" * 60)
    print("SAMPLE VERIFIED QUESTION")
    print("=" * 60)

    print(
        f"Category: "
        f"{question.get('category')}"
    )

    print(
        f"Difficulty: "
        f"{question.get('difficulty')}"
    )

    print(
        f"Family: "
        f"{question.get('pattern_family')}"
    )

    print(
        f"Question: "
        f"{question.get('question_text')}"
    )

    print("\nSequence:")

    for index, svg in enumerate(
        question.get(
            "sequence",
            []
        ),
        start=1,
    ):

        print(
            f"{index}. {svg}"
        )

    print("\nOptions:")

    for label, svg in (
        question.get(
            "options",
            {}
        ).items()
    ):

        print(
            f"{label}. {svg}"
        )

    print(
        "\nCorrect Answer:",
        question.get(
            "correct_answer"
        ),
    )

    print(
        "\nExact Fingerprint:",
        question.get(
            "exact_fingerprint"
        ),
    )

    print(
        "\nStructural Fingerprint:",
        question.get(
            "structural_fingerprint"
        ),
    )

    print(
        "\nValidation Status:",
        question.get(
            "validation_status"
        ),
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    run_diversity_plan_test()

    run_direct_family_test()
    run_100_question_test()