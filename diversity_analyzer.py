from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def load_bank(path):
    with open(path, "r", encoding="utf-8") as f:
        return [
            json.loads(line)
            for line in f
            if line.strip()
        ]


def position_pattern(question):
    positions = question["missing_positions"]

    normalized = sorted(
        (r, c)
        for r, c in positions
    )

    return tuple(normalized)


def row_pattern(question):
    return tuple(
        sorted(
            r
            for r, _ in question["missing_positions"]
        )
    )


def column_pattern(question):
    return tuple(
        sorted(
            c
            for _, c in question["missing_positions"]
        )
    )


def row_count_pattern(question):
    counts = Counter(
        r
        for r, _ in question["missing_positions"]
    )

    size = question["size"]

    return tuple(
        counts[r]
        for r in range(size)
    )


def column_count_pattern(question):
    counts = Counter(
        c
        for _, c in question["missing_positions"]
    )

    size = question["size"]

    return tuple(
        counts[c]
        for c in range(size)
    )


def answer_pattern(question):
    return tuple(
        question["correct_answers"]
    )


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

    print("=" * 75)
    print("LATIN SQUARE DIVERSITY ANALYZER")
    print("=" * 75)

    if total == 0:
        print("[FAIL] Bank is empty.")
        raise SystemExit(1)

    difficulty_size = defaultdict(Counter)
    difficulty_blanks = defaultdict(Counter)

    position_patterns = Counter()
    row_patterns = Counter()
    column_patterns = Counter()
    row_count_patterns = Counter()
    column_count_patterns = Counter()
    answer_patterns = Counter()

    sizes = Counter()
    blanks = Counter()
    modes = Counter()

    for question in bank:

        difficulty = question["difficulty"]
        size = question["size"]
        blank_count = len(
            question["missing_positions"]
        )

        sizes[size] += 1
        blanks[blank_count] += 1

        difficulty_size[difficulty][size] += 1
        difficulty_blanks[difficulty][
            blank_count
        ] += 1

        position_patterns[
            position_pattern(question)
        ] += 1

        row_patterns[
            row_pattern(question)
        ] += 1

        column_patterns[
            column_pattern(question)
        ] += 1

        row_count_patterns[
            row_count_pattern(question)
        ] += 1

        column_count_patterns[
            column_count_pattern(question)
        ] += 1

        answer_patterns[
            answer_pattern(question)
        ] += 1

    print("\nGRID SIZE DISTRIBUTION")

    for size in [4, 5, 6, 7]:

        count = sizes[size]

        percentage = (
            count / total * 100
        )

        print(
            f"  {size}x{size}: "
            f"{count} ({percentage:.1f}%)"
        )

    print("\nDIFFICULTY × SIZE")

    for difficulty in [
        "easy",
        "medium",
        "hard"
    ]:

        values = difficulty_size[
            difficulty
        ]

        print(f"\n  {difficulty.upper()}")

        for size in [4, 5, 6, 7]:

            print(
                f"    {size}x{size}: "
                f"{values[size]}"
            )

    print("\nMISSING CELL COUNT")

    for count in sorted(blanks):

        print(
            f"  {count} blank(s): "
            f"{blanks[count]}"
        )

    print("\nDIFFICULTY × BLANK COUNT")

    for difficulty in [
        "easy",
        "medium",
        "hard"
    ]:

        print(
            f"\n  {difficulty.upper()}"
        )

        for count in sorted(
            difficulty_blanks[difficulty]
        ):

            print(
                f"    {count} blank(s): "
                f"{difficulty_blanks[difficulty][count]}"
            )

    print("\nSTRUCTURAL DIVERSITY")

    metrics = [
        (
            "Missing-position patterns",
            position_patterns
        ),
        (
            "Row patterns",
            row_patterns
        ),
        (
            "Column patterns",
            column_patterns
        ),
        (
            "Row-count patterns",
            row_count_patterns
        ),
        (
            "Column-count patterns",
            column_count_patterns
        ),
        (
            "Answer patterns",
            answer_patterns
        ),
    ]

    for name, counter in metrics:

        unique = len(counter)

        ratio = unique / total

        max_frequency = max(
            counter.values()
        )

        print(
            f"  {name}: "
            f"{unique}/{total} "
            f"({ratio:.2%}) | "
            f"max repetition={max_frequency}"
        )

    print("\nMOST REPEATED POSITION PATTERNS")

    repeated = [
        (pattern, count)
        for pattern, count
        in position_patterns.items()
        if count > 1
    ]

    repeated.sort(
        key=lambda x: x[1],
        reverse=True
    )

    if repeated:

        for pattern, count in repeated[:10]:

            print(
                f"  {count}x -> {pattern}"
            )

    else:

        print(
            "  None"
        )

    print("\nMOST REPEATED ANSWER PATTERNS")

    repeated_answers = [
        (pattern, count)
        for pattern, count
        in answer_patterns.items()
        if count > 1
    ]

    repeated_answers.sort(
        key=lambda x: x[1],
        reverse=True
    )

    if repeated_answers:

        for pattern, count in repeated_answers[:10]:

            print(
                f"  {count}x -> {pattern}"
            )

    else:

        print(
            "  None"
        )

    # Basic diversity requirements.
    required_sizes = {
        4: 0.05,
        5: 0.10,
        6: 0.20,
        7: 0.10,
    }

    size_pass = all(
        sizes[size] / total >= minimum
        for size, minimum
        in required_sizes.items()
    )

    position_ratio = (
        len(position_patterns) / total
    )

    row_ratio = (
        len(row_patterns) / total
    )

    column_ratio = (
        len(column_patterns) / total
    )

    answer_ratio = (
        len(answer_patterns) / total
    )

    diversity_pass = all([
        position_ratio >= 0.25,
        row_ratio >= 0.10,
        column_ratio >= 0.10,
        answer_ratio >= 0.50,
    ])

    print("\n" + "=" * 75)

    print(
        f"Size diversity: "
        f"{'PASS' if size_pass else 'FAIL'}"
    )

    print(
        f"Position diversity: "
        f"{'PASS' if position_ratio >= 0.25 else 'FAIL'}"
    )

    print(
        f"Row-pattern diversity: "
        f"{'PASS' if row_ratio >= 0.10 else 'FAIL'}"
    )

    print(
        f"Column-pattern diversity: "
        f"{'PASS' if column_ratio >= 0.10 else 'FAIL'}"
    )

    print(
        f"Answer-pattern diversity: "
        f"{'PASS' if answer_ratio >= 0.50 else 'FAIL'}"
    )

    print(
        f"Overall diversity: "
        f"{'PASS' if size_pass and diversity_pass else 'FAIL'}"
    )

    print("=" * 75)

    raise SystemExit(
        0
        if size_pass and diversity_pass
        else 1
    )


if __name__ == "__main__":
    main()
