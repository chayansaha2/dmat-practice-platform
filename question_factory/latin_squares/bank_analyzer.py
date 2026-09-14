from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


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

    difficulties = Counter()
    sizes = Counter()
    blanks = Counter()

    fingerprints = []
    structural = []

    verified = 0
    valid_options = 0

    for question in bank:

        difficulties[
            question["difficulty"]
        ] += 1

        sizes[
            question["size"]
        ] += 1

        blanks[
            len(question[
                "missing_positions"
            ])
        ] += 1

        fingerprints.append(
            question["fingerprint"]
        )

        structural.append(
            question[
                "structural_fingerprint"
            ]
        )

        if question[
            "validation_status"
        ] == "verified":
            verified += 1

        options = question["options"]

        if (
            set(options.keys())
            == {"A", "B", "C", "D"}
            and len(set(options.values()))
            == 4
            and question["correct_options"]
            in options
        ):
            valid_options += 1

    exact_unique = len(
        set(fingerprints)
    )

    structural_unique = len(
        set(structural)
    )

    total = len(bank)

    print("=" * 70)
    print("LATIN SQUARE BANK ANALYZER")
    print("=" * 70)

    print(f"Total questions: {total}")

    print("\nDifficulty:")
    for d in [
        "easy",
        "medium",
        "hard"
    ]:
        print(
            f"  {d}: "
            f"{difficulties[d]}"
        )

    print("\nGrid sizes:")
    for size in [
        4, 5, 6, 7
    ]:
        print(
            f"  {size}x{size}: "
            f"{sizes[size]}"
        )

    print("\nMissing cells:")
    for count in sorted(blanks):
        print(
            f"  {count}: "
            f"{blanks[count]}"
        )

    print("\nValidation:")
    print(
        f"  Verified: "
        f"{verified}/{total}"
    )

    print(
        f"  Valid options: "
        f"{valid_options}/{total}"
    )

    print("\nUniqueness:")
    print(
        f"  Exact: "
        f"{exact_unique}/{total}"
    )

    print(
        f"  Structural: "
        f"{structural_unique}/{total}"
    )

    exact_pass = (
        exact_unique == total
    )

    structural_pass = (
        structural_unique / total
        >= 0.95
        if total
        else False
    )

    passed = all([
        total > 0,
        verified == total,
        valid_options == total,
        exact_pass,
        structural_pass,
        difficulties["easy"] > 0,
        difficulties["medium"] > 0,
        difficulties["hard"] > 0,
        sizes[4] > 0,
        sizes[5] > 0,
        sizes[6] > 0,
        sizes[7] > 0,
    ])

    print("\n" + "=" * 70)

    if passed:
        print(
            "[PASS] LATIN SQUARE BANK ANALYSIS PASSED"
        )
    else:
        print(
            "[FAIL] LATIN SQUARE BANK ANALYSIS FAILED"
        )

    print("=" * 70)

    raise SystemExit(
        0 if passed else 1
    )


if __name__ == "__main__":
    main()
