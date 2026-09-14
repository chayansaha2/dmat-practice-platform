from __future__ import annotations

"""
dMAT Figure Sequence Bank Generator

Controlled generation flow:

    Diversity Plan
        ↓
    FigureQuestionPipeline
        ↓
    Generate requested family
        ↓
    Validate
        ↓
    Uniqueness
        ↓
    Save verified question to JSONL

This version is intentionally conservative:
- It generates only verified questions.
- It preserves exact/structural fingerprints.
- It supports a clean 34-question diversity test.
- It can continue an existing bank without duplicating fingerprints.
- It writes incrementally so an interrupted run does not lose all work.

Production generation should be done in the cloud, not on the student's PC.
"""

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
import argparse
import json
import shutil
import time


# ============================================================
# PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

DEFAULT_BANK_PATH = DATA_DIR / "figure_sequence_bank.jsonl"
DEFAULT_PROGRESS_PATH = DATA_DIR / "generation_progress.json"


# ============================================================
# BALANCED DIVERSITY PLAN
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

FAMILY_DIFFICULTY: Dict[str, str] = {
    family: "easy"
    for family in EASY_FAMILIES
}

FAMILY_DIFFICULTY.update({
    family: "medium"
    for family in MEDIUM_FAMILIES
})

FAMILY_DIFFICULTY.update({
    family: "hard"
    for family in HARD_FAMILIES
})

ALL_FAMILIES = (
    EASY_FAMILIES
    + MEDIUM_FAMILIES
    + HARD_FAMILIES
)


# ============================================================
# JSON SERIALIZATION
# ============================================================

def make_json_serializable(value: Any) -> Any:
    """
    Convert nested dataclasses/tuples/lists/dicts into JSON-safe data.
    """

    if is_dataclass(value):
        return make_json_serializable(asdict(value))

    if isinstance(value, dict):
        return {
            str(key): make_json_serializable(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_json_serializable(item)
            for item in value
        ]

    if isinstance(value, set):
        return [
            make_json_serializable(item)
            for item in sorted(value, key=str)
        ]

    if isinstance(value, Path):
        return str(value)

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    # Last-resort representation prevents a single unusual object
    # from crashing an otherwise valid bank write.
    return str(value)


# ============================================================
# FAMILY PLAN
# ============================================================

def build_balanced_family_plan(
    per_family: int = 2,
) -> List[Tuple[str, str]]:
    """Build an equal family plan. 2/family = 34 questions."""

    if per_family <= 0:
        raise ValueError("per_family must be greater than zero.")

    plan: List[Tuple[str, str]] = []

    for family in ALL_FAMILIES:
        for _ in range(per_family):
            plan.append((family, FAMILY_DIFFICULTY[family]))

    return plan


def build_100_question_family_targets() -> Dict[str, int]:
    """
    Controlled 100-question target.

    Easy:   7 families × 6 = 42
    Medium: 5 families × 6 + 1 × 5 = 35
    Hard:   3 families × 6 + 1 × 5 = 23
    """

    targets: Dict[str, int] = {}

    for family in EASY_FAMILIES:
        targets[family] = 6

    for index, family in enumerate(MEDIUM_FAMILIES):
        targets[family] = 5 if index == len(MEDIUM_FAMILIES) - 1 else 6

    for index, family in enumerate(HARD_FAMILIES):
        targets[family] = 5 if index == len(HARD_FAMILIES) - 1 else 6

    assert sum(targets.values()) == 100
    return targets


def build_missing_100_plan(
    current_family_counts: Dict[str, int],
) -> List[Tuple[str, str]]:
    """Return only the questions missing from the 100-question target."""

    targets = build_100_question_family_targets()
    plan: List[Tuple[str, str]] = []

    for family in ALL_FAMILIES:
        missing = max(
            0,
            targets[family] - current_family_counts.get(family, 0),
        )

        for _ in range(missing):
            plan.append((family, FAMILY_DIFFICULTY[family]))

    return plan


def build_5000_question_family_targets() -> Dict[str, int]:
    """
    Production 5,000-question target.

    Easy:   1,700
    Medium: 1,700
    Hard:   1,600
    Total:  5,000
    """

    targets: Dict[str, int] = {}

    # Easy: 1,700 across 7 families
    for index, family in enumerate(EASY_FAMILIES):
        targets[family] = (
            242 if index == len(EASY_FAMILIES) - 1
            else 243
        )

    # Medium: 1,700 across 6 families
    for index, family in enumerate(MEDIUM_FAMILIES):
        targets[family] = (
            284 if index < 2
            else 283
        )

    # Hard: 1,600 across 4 families
    for family in HARD_FAMILIES:
        targets[family] = 400

    assert sum(targets.values()) == 5000

    return targets


def build_missing_5000_plan(
    current_family_counts: Dict[str, int],
) -> List[Tuple[str, str]]:
    """
    Return only the questions missing from the
    5,000-question production family quotas.
    """

    targets = build_5000_question_family_targets()

    plan: List[Tuple[str, str]] = []

    for family in ALL_FAMILIES:

        current = current_family_counts.get(
            family,
            0,
        )

        missing = max(
            0,
            targets[family] - current,
        )

        difficulty = FAMILY_DIFFICULTY[family]

        for _ in range(missing):
            plan.append(
                (family, difficulty)
            )

    return plan


# ============================================================
# BANK GENERATOR
# ============================================================

class QuestionBankGenerator:
    """
    Generate and persist verified Figure Sequence questions.
    """

    def __init__(
        self,
        bank_path: Optional[Path] = None,
        progress_path: Optional[Path] = None,
        seed: int = 12345,
    ) -> None:

        self.bank_path = (
            Path(bank_path)
            if bank_path is not None
            else DEFAULT_BANK_PATH
        )

        self.progress_path = (
            Path(progress_path)
            if progress_path is not None
            else DEFAULT_PROGRESS_PATH
        )

        self.seed = seed

        self.bank_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.questions: List[Dict[str, Any]] = []
        self.exact_fingerprints: set[str] = set()
        self.structural_fingerprints: set[str] = set()

        self.stats: Dict[str, int] = {
            "generated": 0,
            "accepted": 0,
            "rejected": 0,
            "generation_errors": 0,
        }

        self._load_existing_bank()

    # --------------------------------------------------------
    # LOAD
    # --------------------------------------------------------

    def _load_existing_bank(self) -> None:
        """
        Load existing JSONL bank and rebuild duplicate indexes.
        """

        if not self.bank_path.exists():
            return

        with self.bank_path.open(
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
                        f"Invalid JSON in bank at "
                        f"line {line_number}: {error}"
                    ) from error

                if not isinstance(question, dict):
                    continue

                self.questions.append(question)

                exact = question.get(
                    "exact_fingerprint"
                )

                structural = question.get(
                    "structural_fingerprint"
                )

                if exact:
                    self.exact_fingerprints.add(
                        str(exact)
                    )

                if structural:
                    self.structural_fingerprints.add(
                        str(structural)
                    )

    # --------------------------------------------------------
    # SAVE
    # --------------------------------------------------------

    def _append_question(
        self,
        question: Dict[str, Any],
    ) -> None:
        """
        Append one verified question immediately.
        """

        safe_question = make_json_serializable(
            question
        )

        with self.bank_path.open(
            "a",
            encoding="utf-8",
        ) as handle:

            handle.write(
                json.dumps(
                    safe_question,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
            )

            handle.write("\n")

        self.questions.append(
            safe_question
        )

    # --------------------------------------------------------
    # PROGRESS
    # --------------------------------------------------------

    def _write_progress(
        self,
        plan: List[Tuple[str, str]],
        completed: int,
    ) -> None:

        progress = {
            "updated_at": time.time(),
            "seed": self.seed,
            "bank_path": str(self.bank_path),
            "planned_total": len(plan),
            "completed": completed,
            "remaining": max(
                0,
                len(plan) - completed,
            ),
            "stats": self.stats,
            "family_counts": self.family_counts(),
            "difficulty_counts": self.difficulty_counts(),
        }

        with self.progress_path.open(
            "w",
            encoding="utf-8",
        ) as handle:

            json.dump(
                progress,
                handle,
                indent=2,
                ensure_ascii=False,
            )

    # --------------------------------------------------------
    # RESET
    # --------------------------------------------------------

    def reset_bank(self) -> None:
        """
        Safely reset the bank.

        Existing files are moved into a timestamped backup directory.
        """

        timestamp = time.strftime(
            "%Y%m%d_%H%M%S"
        )

        backup_dir = (
            self.bank_path.parent
            / f"backup_{timestamp}"
        )

        backup_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        if self.bank_path.exists():
            shutil.move(
                str(self.bank_path),
                str(
                    backup_dir
                    / self.bank_path.name
                ),
            )

        if self.progress_path.exists():
            shutil.move(
                str(self.progress_path),
                str(
                    backup_dir
                    / self.progress_path.name
                ),
            )

        self.questions.clear()
        self.exact_fingerprints.clear()
        self.structural_fingerprints.clear()

        self.stats = {
            "generated": 0,
            "accepted": 0,
            "rejected": 0,
            "generation_errors": 0,
        }

        print(
            f"Previous bank backed up to: "
            f"{backup_dir}"
        )

    # --------------------------------------------------------
    # COUNTS
    # --------------------------------------------------------

    def family_counts(self) -> Dict[str, int]:
        counts = {
            family: 0
            for family in ALL_FAMILIES
        }

        for question in self.questions:

            family = question.get(
                "pattern_family"
            )

            if family in counts:
                counts[family] += 1

        return counts

    def difficulty_counts(self) -> Dict[str, int]:
        counts = {
            "easy": 0,
            "medium": 0,
            "hard": 0,
        }

        for question in self.questions:

            difficulty = question.get(
                "difficulty"
            )

            if difficulty in counts:
                counts[difficulty] += 1

        return counts

    # --------------------------------------------------------
    # DIVERSITY DEFICITS
    # --------------------------------------------------------

    def build_missing_plan(
        self,
        target_per_family: int = 2,
    ) -> List[Tuple[str, str]]:
        """
        Create only the missing family quota.

        This allows an existing bank to continue growing without
        regenerating families that already reached the requested quota.
        """

        counts = self.family_counts()

        plan: List[Tuple[str, str]] = []

        for family in ALL_FAMILIES:

            missing = max(
                0,
                target_per_family
                - counts.get(family, 0),
            )

            difficulty = FAMILY_DIFFICULTY[
                family
            ]

            for _ in range(missing):
                plan.append(
                    (family, difficulty)
                )

        return plan

    # --------------------------------------------------------
    # PIPELINE
    # --------------------------------------------------------

    @staticmethod
    def _create_pipeline(seed: int):
        """
        Import the pipeline lazily so this bank module remains lightweight.
        """

        from pipeline import (
            FigureQuestionPipeline,
        )

        return FigureQuestionPipeline(
            seed=seed
        )

    # --------------------------------------------------------
    # GENERATE ONE
    # --------------------------------------------------------

    def generate_one(
        self,
        pipeline,
        family: str,
        difficulty: str,
        max_attempts: int = 20,
    ) -> Optional[Dict[str, Any]]:
        """
        Generate one verified question for exactly one requested family.

        A failed candidate does not consume a family quota.
        """

        if family not in FAMILY_DIFFICULTY:
            raise ValueError(
                f"Unknown family: {family}"
            )

        expected_difficulty = (
            FAMILY_DIFFICULTY[family]
        )

        if difficulty != expected_difficulty:
            raise ValueError(
                f"Family '{family}' belongs to "
                f"difficulty '{expected_difficulty}', "
                f"not '{difficulty}'."
            )

        for attempt in range(
            1,
            max_attempts + 1,
        ):

            self.stats["generated"] += 1

            try:
                valid, question, reasons = (
                    pipeline.generate_one_for_family(
                        family=family,
                        difficulty=difficulty,
                    )
                )

            except Exception as error:
                self.stats[
                    "generation_errors"
                ] += 1

                if attempt == max_attempts:
                    print(
                        f"[ERROR] {family}: "
                        f"{error}"
                    )

                continue

            if not valid or question is None:
                self.stats["rejected"] += 1
                continue

            exact = question.get(
                "exact_fingerprint"
            )

            structural = question.get(
                "structural_fingerprint"
            )

            # ------------------------------------------------
            # Bank-level duplicate protection
            # ------------------------------------------------

            if (
                exact
                and str(exact)
                in self.exact_fingerprints
            ):
                self.stats["rejected"] += 1
                continue

            # Structural duplicates are not automatically rejected
            # at bank level if the pipeline accepted them. The pipeline's
            # uniqueness engine is the authority for structural validity.
            #
            # We still retain the structural index for reporting.

            if question.get(
                "validation_status"
            ) != "verified":
                self.stats["rejected"] += 1
                continue

            if question.get(
                "pattern_family"
            ) != family:
                self.stats["rejected"] += 1
                continue

            if question.get(
                "difficulty"
            ) != difficulty:
                self.stats["rejected"] += 1
                continue

            # ------------------------------------------------
            # Accept
            # ------------------------------------------------

            self._append_question(
                question
            )

            if exact:
                self.exact_fingerprints.add(
                    str(exact)
                )

            if structural:
                self.structural_fingerprints.add(
                    str(structural)
                )

            self.stats["accepted"] += 1

            return question

        return None

    # --------------------------------------------------------
    # GENERATE PLAN
    # --------------------------------------------------------

    def generate_plan(
        self,
        plan: List[Tuple[str, str]],
        seed_offset: int = 0,
        max_attempts_per_question: int = 20,
    ) -> List[Dict[str, Any]]:
        """
        Execute an explicit family plan.

        Every accepted question must match the exact requested family
        and difficulty.
        """

        pipeline = self._create_pipeline(
            seed=self.seed + seed_offset
        )

        accepted: List[Dict[str, Any]] = []

        completed = 0

        for index, (
            family,
            difficulty,
        ) in enumerate(
            plan,
            start=1,
        ):

            question = self.generate_one(
                pipeline=pipeline,
                family=family,
                difficulty=difficulty,
                max_attempts=max_attempts_per_question,
            )

            if question is None:
                self._write_progress(
                    plan=plan,
                    completed=completed,
                )

                raise RuntimeError(
                    "Could not generate a verified "
                    f"question for family '{family}' "
                    f"at difficulty '{difficulty}' "
                    f"after "
                    f"{max_attempts_per_question} "
                    "attempts."
                )

            accepted.append(question)
            completed += 1

            self._write_progress(
                plan=plan,
                completed=completed,
            )

            print(
                f"[{index:02d}/{len(plan):02d}] "
                f"{difficulty.upper():6s} | "
                f"{family}"
            )

        return accepted

    # --------------------------------------------------------
    # CONTROLLED 34 TEST
    # --------------------------------------------------------

    def run_controlled_34_test(
        self,
        reset: bool = False,
    ) -> List[Dict[str, Any]]:
        """Generate a clean balanced 34-question bank."""

        if reset:
            self.reset_bank()

        if self.questions:
            raise RuntimeError(
                "Controlled 34 test requires an empty bank. "
                "Run with --reset to safely back up the existing bank."
            )

        plan = build_balanced_family_plan(per_family=2)

        print("=" * 60)
        print("dMAT CONTROLLED 34-QUESTION BANK TEST")
        print("=" * 60)

        questions = self.generate_plan(
            plan=plan,
            max_attempts_per_question=30,
        )

        self.verify_controlled_bank(expected_per_family=2)

        print("=" * 60)
        print("CONTROLLED 34-QUESTION BANK TEST PASSED")
        print("=" * 60)

        return questions

    # --------------------------------------------------------
    # CONTROLLED 100 TEST
    # --------------------------------------------------------

    def run_controlled_100_test(
        self,
        reset: bool = False,
    ) -> List[Dict[str, Any]]:
        """
        Generate/complete the controlled 100-question bank.

        With reset=False, an existing 34-question bank is preserved and
        only the missing 66 questions are generated.
        """

        if reset:
            self.reset_bank()

        targets = build_100_question_family_targets()

        plan = build_missing_100_plan(
            self.family_counts()
        )

        print("=" * 60)
        print("dMAT CONTROLLED 100-QUESTION BANK TEST")
        print("=" * 60)
        print("Target difficulty distribution:")
        print("  Easy:   42")
        print("  Medium: 35")
        print("  Hard:   23")
        print()
        print(f"Existing questions: {len(self.questions)}")
        print(f"Questions to generate: {len(plan)}")

        if plan:
            self.generate_plan(
                plan=plan,
                max_attempts_per_question=30,
            )

        self.verify_100_bank(targets)

        print("=" * 60)
        print("CONTROLLED 100-QUESTION BANK TEST PASSED")
        print("=" * 60)

        return self.questions

    # --------------------------------------------------------
    # 100-BANK VERIFICATION
    # --------------------------------------------------------

    def verify_100_bank(
        self,
        expected_targets: Optional[Dict[str, int]] = None,
    ) -> None:

        if expected_targets is None:
            expected_targets = build_100_question_family_targets()

        expected_total = sum(expected_targets.values())
        family_counts = self.family_counts()
        difficulty_counts = self.difficulty_counts()

        print()
        print("=" * 60)
        print("100-QUESTION BANK VERIFICATION")
        print("=" * 60)

        print(f"Total questions: {len(self.questions)}")
        print()
        print("Family distribution:")

        for family in ALL_FAMILIES:
            print(
                f"{family:<32} "
                f"{family_counts[family]:>2} / "
                f"{expected_targets[family]}"
            )

        print()
        print(f"Easy:   {difficulty_counts['easy']} / 42")
        print(f"Medium: {difficulty_counts['medium']} / 35")
        print(f"Hard:   {difficulty_counts['hard']} / 23")

        assert len(self.questions) == expected_total, (
            f"Expected {expected_total} questions, "
            f"got {len(self.questions)}"
        )

        for family in ALL_FAMILIES:
            assert family_counts[family] == expected_targets[family], (
                f"Family quota mismatch: {family} "
                f"expected {expected_targets[family]}, "
                f"got {family_counts[family]}"
            )

        assert difficulty_counts["easy"] == 42
        assert difficulty_counts["medium"] == 35
        assert difficulty_counts["hard"] == 23

        exact = [
            q.get("exact_fingerprint")
            for q in self.questions
        ]
        exact = [value for value in exact if value]

        structural = [
            q.get("structural_fingerprint")
            for q in self.questions
        ]
        structural = [value for value in structural if value]

        assert len(exact) == expected_total
        assert len(set(exact)) == expected_total

        assert len(structural) == expected_total

        for question in self.questions:
            assert question.get("validation_status") == "verified"
            assert question.get("pattern_family") in ALL_FAMILIES
            assert question.get("difficulty") in {
                "easy",
                "medium",
                "hard",
            }

            options = question.get("options")
            assert isinstance(options, dict)
            assert len(options) == 4

        print()
        print(f"Verified:                 {len(self.questions)}")
        print(f"Unique exact:             {len(set(exact))}")
        print(f"Structural fingerprints: {len(set(structural))}")
        print("Invalid option counts:    0")
        print("All validation statuses:  verified")

    # --------------------------------------------------------
    # VERIFY 34
    # --------------------------------------------------------

    def verify_controlled_bank(
        self,
        expected_per_family: int = 2,
    ) -> None:

        expected_total = len(ALL_FAMILIES) * expected_per_family
        family_counts = self.family_counts()
        difficulty_counts = self.difficulty_counts()

        assert len(self.questions) == expected_total

        for family in ALL_FAMILIES:
            assert family_counts[family] == expected_per_family

        assert difficulty_counts["easy"] == 14
        assert difficulty_counts["medium"] == 12
        assert difficulty_counts["hard"] == 8

        exact = [
            q.get("exact_fingerprint")
            for q in self.questions
            if q.get("exact_fingerprint")
        ]

        assert len(exact) == expected_total
        assert len(set(exact)) == expected_total

        for question in self.questions:
            assert question.get("validation_status") == "verified"
            assert len(question.get("options", {})) == 4

        print()
        print(f"Verified:              {len(self.questions)}")
        print(f"Unique exact:          {len(set(exact))}")
        print("Invalid option counts: 0")
        print("All validation statuses: verified")

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    def summary(self) -> Dict[str, Any]:
        return {
            "total": len(self.questions),
            "difficulty": self.difficulty_counts(),
            "families": self.family_counts(),
            "exact_unique": len(
                self.exact_fingerprints
            ),
            "structural_unique": len(
                self.structural_fingerprints
            ),
            "stats": dict(self.stats),
            "bank_path": str(
                self.bank_path
            ),
        }


# ============================================================
# CLI
# ============================================================

def parse_args() -> argparse.Namespace:

    parser = argparse.ArgumentParser(
        description=(
            "Generate the dMAT Figure Sequence "
            "question bank."
        )
    )

    parser.add_argument(
        "--test-34",
        action="store_true",
        help=(
            "Generate a clean balanced "
            "34-question test bank."
        ),
    )

    parser.add_argument(
        "--test-100",
        action="store_true",
        help=(
            "Generate/complete the controlled "
            "100-question test bank."
        ),
    )

    parser.add_argument(
        "--generate-5000",
        action="store_true",
        help=(
            "Generate/complete the production "
            "5,000-question figure sequence bank."
        ),
    )

    parser.add_argument(
        "--reset",
        action="store_true",
        help=(
            "Backup the current bank and "
            "start from an empty bank."
        ),
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=12345,
        help="Random seed.",
    )

    parser.add_argument(
        "--bank",
        type=str,
        default=None,
        help="Optional JSONL bank path.",
    )

    parser.add_argument(
        "--progress",
        type=str,
        default=None,
        help="Optional progress JSON path.",
    )

    return parser.parse_args()


def main() -> None:

    args = parse_args()

    bank_path = (
        Path(args.bank)
        if args.bank
        else DEFAULT_BANK_PATH
    )

    progress_path = (
        Path(args.progress)
        if args.progress
        else DEFAULT_PROGRESS_PATH
    )

    generator = QuestionBankGenerator(
        bank_path=bank_path,
        progress_path=progress_path,
        seed=args.seed,
    )

    if args.test_34:

        generator.run_controlled_34_test(
            reset=args.reset
        )

        print()
        print(
            json.dumps(
                generator.summary(),
                indent=2,
                ensure_ascii=False,
            )
        )

        return

    if args.test_100:

        generator.run_controlled_100_test(
            reset=args.reset
        )

        print()
        print(
            json.dumps(
                generator.summary(),
                indent=2,
                ensure_ascii=False,
            )
        )

        return

    if args.generate_5000:

        if args.reset:
            generator.reset_bank()

        plan = build_missing_5000_plan(
            generator.family_counts()
        )

        if not plan:
            print(
                "The production 5,000-question target "
                "is already satisfied."
            )

            print(
                json.dumps(
                    generator.summary(),
                    indent=2,
                    ensure_ascii=False,
                )
            )

            return

        print("=" * 60)
        print("dMAT FIGURE SEQUENCE 5,000 BANK GENERATOR")
        print("=" * 60)

        print(
            f"Existing questions: "
            f"{len(generator.questions)}"
        )

        print(
            f"Questions to generate: "
            f"{len(plan)}"
        )

        print()
        print("Target distribution:")
        print("  Easy:   1,700")
        print("  Medium: 1,700")
        print("  Hard:   1,600")
        print("  Total:  5,000")
        print()

        generator.generate_plan(
            plan=plan,
            max_attempts_per_question=30,
        )

        print()
        print(
            json.dumps(
                generator.summary(),
                indent=2,
                ensure_ascii=False,
            )
        )

        return

    # Safe default:
    # continue an existing bank toward the controlled 100-question target.
    plan = build_missing_100_plan(
        generator.family_counts()
    )

    if not plan:
        print(
            "The controlled 100-question target "
            "is already satisfied."
        )
        print(
            json.dumps(
                generator.summary(),
                indent=2,
                ensure_ascii=False,
            )
        )
        return

    print("=" * 60)
    print("dMAT FIGURE SEQUENCE BANK GENERATOR")
    print("=" * 60)

    print(
        f"Existing questions: "
        f"{len(generator.questions)}"
    )

    print(
        f"Missing quota questions: "
        f"{len(plan)}"
    )

    generator.generate_plan(
        plan=plan,
        max_attempts_per_question=30,
    )

    print()
    print(
        json.dumps(
            generator.summary(),
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
