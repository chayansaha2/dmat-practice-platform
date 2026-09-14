from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def load_bank(path):
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def position_pattern(q):
    return tuple(
        sorted(
            (int(r), int(c))
            for r, c in q["missing_positions"]
        )
    )


def row_pattern(q):
    return tuple(
        sorted(
            int(r)
            for r, _ in q["missing_positions"]
        )
    )


def column_pattern(q):
    return tuple(
        sorted(
            int(c)
            for _, c in q["missing_positions"]
        )
    )


def row_count_pattern(q):
    size = q["size"]
    counts = Counter(r for r, _ in q["missing_positions"])
    return tuple(counts[r] for r in range(size))


def column_count_pattern(q):
    size = q["size"]
    counts = Counter(c for _, c in q["missing_positions"])
    return tuple(counts[c] for c in range(size))


def answer_pattern(q):
    return tuple(q["correct_answers"])


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--bank",
        default="data/latin_square_bank.jsonl"
    )

    args = parser.parse_args()

    bank = load_bank(Path(args.bank))
    total = len(bank)

    if total == 0:
        print("[FAIL] Bank is empty.")
        raise SystemExit(1)

    sizes = Counter()
    blanks = Counter()

    difficulty_size = defaultdict(Counter)
    difficulty_blanks = defaultdict(Counter)

    positions = Counter()
    rows = Counter()
    columns = Counter()
    row_counts = Counter()
    column_counts = Counter()
    answers = Counter()

    for q in bank:

        difficulty = q["difficulty"]
        size = q["size"]
        blank_count = len(q["missing_positions"])

        sizes[size] += 1
        blanks[blank_count] += 1

        difficulty_size[difficulty][size] += 1
        difficulty_blanks[difficulty][blank_count] += 1

        positions[position_pattern(q)] += 1
        rows[row_pattern(q)] += 1
        columns[column_pattern(q)] += 1
        row_counts[row_count_pattern(q)] += 1
        column_counts[column_count_pattern(q)] += 1
        answers[answer_pattern(q)] += 1

    print("=" * 75)
    print("LATIN SQUARE DIVERSITY ANALYZER")
    print("=" * 75)

    print(f"\nTotal questions: {total}")

    print("\nGRID SIZE DISTRIBUTION")

    for size in [4, 5, 6, 7]:

        count = sizes[size]

        print(
            f"  {size}x{size}: "
            f"{count} "
            f"({count / total:.1%})"
        )

    print("\nDIFFICULTY × SIZE")

    for difficulty in ["easy", "medium", "hard"]:

        print(f"\n  {difficulty.upper()}")

        for size in [4, 5, 6, 7]:

            print(
                f"    {size}x{size}: "
                f"{difficulty_size[difficulty][size]}"
            )

    print("\nMISSING CELL COUNT")

    for count in sorted(blanks):

        print(
            f"  {count} blank(s): "
            f"{blanks[count]}"
        )

    print("\nDIFFICULTY × BLANK COUNT")

    for difficulty in ["easy", "medium", "hard"]:

        print(f"\n  {difficulty.upper()}")

        for count in sorted(
            difficulty_blanks[difficulty]
        ):

            print(
                f"    {count} blank(s): "
                f"{difficulty_blanks[difficulty][count]}"
            )

    print("\nSTRUCTURAL DIVERSITY")

    metrics = [
        ("Missing-position patterns", positions),
        ("Row patterns", rows),
        ("Column patterns", columns),
        ("Row-count patterns", row_counts),
        ("Column-count patterns", column_counts),
        ("Answer patterns", answers),
    ]

    ratios = {}

    for name, counter in metrics:

        unique = len(counter)
        ratio = unique / total
        maximum = max(counter.values())

        ratios[name] = ratio

        print(
            f"  {name}: "
            f"{unique}/{total} "
            f"({ratio:.2%}) | "
            f"max repetition={maximum}"
        )

    print("\nMOST REPEATED POSITION PATTERNS")

    repeated = sorted(
        [
            (pattern, count)
            for pattern, count in positions.items()
            if count > 1
        ],
        key=lambda x: x[1],
        reverse=True
    )

    if repeated:

        for pattern, count in repeated[:10]:

            print(
                f"  {count}x -> {pattern}"
            )

    else:

        print("  None")

    print("\nMOST REPEATED ANSWER PATTERNS")

    repeated_answers = sorted(
        [
            (pattern, count)
            for pattern, count in answers.items()
            if count > 1
        ],
        key=lambda x: x[1],
        reverse=True
    )

    if repeated_answers:

        for pattern, count in repeated_answers[:10]:

            print(
                f"  {count}x -> {pattern}"
            )

    else:

        print("  None")

    # Minimum diversity requirements for the 500-test.
    size_requirements = {
        4: 0.05,
        5: 0.10,
        6: 0.20,
        7: 0.10,
    }

    size_pass = all(
        sizes[size] / total >= minimum
        for size, minimum
        in size_requirements.items()
    )

    position_pass = (
        ratios["Missing-position patterns"] >= 0.25
    )

    row_pass = (
        ratios["Row patterns"] >= 0.10
    )

    column_pass = (
        ratios["Column patterns"] >= 0.10
    )

    answer_pass = (
        ratios["Answer patterns"] >= 0.50
    )

    overall = all([
        size_pass,
        position_pass,
        row_pass,
        column_pass,
        answer_pass,
    ])

    print("\n" + "=" * 75)

    print(
        f"Size diversity: "
        f"{'PASS' if size_pass else 'FAIL'}"
    )

    print(
        f"Position diversity: "
        f"{'PASS' if position_pass else 'FAIL'}"
    )

    print(
        f"Row-pattern diversity: "
        f"{'PASS' if row_pass else 'FAIL'}"
    )

    print(
        f"Column-pattern diversity: "
        f"{'PASS' if column_pass else 'FAIL'}"
    )

    print(
        f"Answer-pattern diversity: "
        f"{'PASS' if answer_pass else 'FAIL'}"
    )

    print(
        f"Overall diversity: "
        f"{'PASS' if overall else 'FAIL'}"
    )

    print("=" * 75)

    raise SystemExit(0 if overall else 1)


if __name__ == "__main__":
    main()
