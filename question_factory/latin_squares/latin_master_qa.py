from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from latin_solver import (
    count_solutions,
)

from latin_validator import (
    validate_complete_square,
    validate_puzzle,
)

from uniqueness import (
    exact_fingerprint,
    structural_fingerprint,
)

from difficulty_validator import (
    validate,
)


def load_bank(path):

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:

        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--bank",
        default="data/latin_square_bank.jsonl"
    )

    args = parser.parse_args()

    bank = load_bank(
        Path(args.bank)
    )

    total = len(bank)

    schema_pass = 0
    square_pass = 0
    puzzle_pass = 0
    solver_pass = 0
    option_pass = 0
    difficulty_pass = 0
    fingerprint_pass = 0

    exact_seen = set()
    structural_seen = set()

    difficulty_counts = Counter()
    size_counts = Counter()
    blank_counts = Counter()

    print("=" * 70)
    print("LATIN SQUARE MASTER QA")
    print("=" * 70)

    for index, question in enumerate(
        bank,
        1
    ):

        required = {
            "category",
            "difficulty",
            "size",
            "question_text",
            "grid",
            "solution_grid",
            "missing_positions",
            "correct_answers",
            "options",
            "correct_options",
            "solution_count",
            "validation_status",
            "source_type",
            "fingerprint",
            "structural_fingerprint",
            "answer_fingerprint",
        }

        if required.issubset(
            question.keys()
        ):
            schema_pass += 1

        if validate_complete_square(
            question["solution_grid"]
        ):
            square_pass += 1

        if validate_puzzle(
            question["grid"]
        ):
            puzzle_pass += 1

        try:

            solution_count = count_solutions(
                question["grid"],
                limit=2
            )

            if solution_count == 1:
                solver_pass += 1

        except Exception:
            pass

        options = question["options"]

        if (
            set(options.keys())
            == {"A", "B", "C", "D"}
            and len(set(options.values()))
            == 4
            and question["correct_options"]
            in options
        ):

            correct_signature = options[
                question["correct_options"]
            ]

            expected_signature = "|".join(
                question["correct_answers"]
            )

            if correct_signature == expected_signature:
                option_pass += 1

        if validate(question):
            difficulty_pass += 1

        expected_exact = exact_fingerprint(
            question
        )

        expected_structural = (
            structural_fingerprint(
                question
            )
        )

        if (
            expected_exact
            == question["fingerprint"]
        ):
            fingerprint_pass += 1

        exact_seen.add(
            question["fingerprint"]
        )

        structural_seen.add(
            question[
                "structural_fingerprint"
            ]
        )

        difficulty_counts[
            question["difficulty"]
        ] += 1

        size_counts[
            question["size"]
        ] += 1

        blank_counts[
            len(question[
                "missing_positions"
            ])
        ] += 1

    print(
        f"\nTotal questions: {total}"
    )

    print(
        f"Schema: "
        f"{schema_pass}/{total}"
    )

    print(
        f"Valid Latin Squares: "
        f"{square_pass}/{total}"
    )

    print(
        f"Valid puzzles: "
        f"{puzzle_pass}/{total}"
    )

    print(
        f"Unique solution: "
        f"{solver_pass}/{total}"
    )

    print(
        f"Options: "
        f"{option_pass}/{total}"
    )

    print(
        f"Difficulty: "
        f"{difficulty_pass}/{total}"
    )

    print(
        f"Fingerprint integrity: "
        f"{fingerprint_pass}/{total}"
    )

    print("\nDifficulty distribution:")

    for d in [
        "easy",
        "medium",
        "hard"
    ]:
        print(
            f"  {d}: "
            f"{difficulty_counts[d]}"
        )

    print("\nGrid size distribution:")

    for size in [
        4, 5, 6, 7
    ]:
        print(
            f"  {size}x{size}: "
            f"{size_counts[size]}"
        )

    print("\nMissing-cell distribution:")

    for count in sorted(
        blank_counts
    ):
        print(
            f"  {count} blanks: "
            f"{blank_counts[count]}"
        )

    exact_ratio = (
        len(exact_seen) / total
        if total
        else 0
    )

    structural_ratio = (
        len(structural_seen) / total
        if total
        else 0
    )

    print("\nUniqueness:")

    print(
        f"  Exact unique: "
        f"{len(exact_seen)}/{total} "
        f"({exact_ratio:.2%})"
    )

    print(
        f"  Structural unique: "
        f"{len(structural_seen)}/{total} "
        f"({structural_ratio:.2%})"
    )

    passed = all([
        total > 0,
        schema_pass == total,
        square_pass == total,
        puzzle_pass == total,
        solver_pass == total,
        option_pass == total,
        difficulty_pass == total,
        fingerprint_pass == total,
        len(exact_seen) == total,
        structural_ratio >= 0.95,
        difficulty_counts["easy"] > 0,
        difficulty_counts["medium"] > 0,
        difficulty_counts["hard"] > 0,
        size_counts[4] > 0,
        size_counts[5] > 0,
        size_counts[6] > 0,
        size_counts[7] > 0,
    ])

    print("\n" + "=" * 70)

    if passed:
        print(
            "[PASS] LATIN SQUARE MASTER QA PASSED"
        )
    else:
        print(
            "[FAIL] LATIN SQUARE MASTER QA FAILED"
        )

    print("=" * 70)

    raise SystemExit(
        0 if passed else 1
    )


if __name__ == "__main__":
    main()
