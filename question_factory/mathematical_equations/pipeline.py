from __future__ import annotations

import json
from pathlib import Path
from collections import Counter

from .bank_generator import build_question


OUTPUT_FILE = Path(
    "question_factory/mathematical_equations/data/"
    "mathematical_equation_production_5000.jsonl"
)

TOTAL_QUESTIONS = 5000

DIFFICULTY_TARGETS = {
    "easy": 1700,
    "medium": 1700,
    "hard": 1600,
}


def generate_bank(
    total: int = TOTAL_QUESTIONS,
    output_file: Path = OUTPUT_FILE,
):
    output_file.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    generated = []
    fingerprints = set()

    difficulty_counts = Counter()
    variable_counts = Counter()

    seed = 100000

    for difficulty, target in DIFFICULTY_TARGETS.items():

        if len(generated) >= total:
            break

        target = min(
            target,
            total - len(generated)
        )

        accepted = 0
        attempts = 0

        while accepted < target:

            attempts += 1

            # Safety against infinite generation loops
            if attempts > target * 100:
                raise RuntimeError(
                    f"Could not generate enough "
                    f"{difficulty} questions."
                )

            question, reason = build_question(
                difficulty=difficulty,
                seed=seed
            )

            seed += 1

            if question is None:
                continue

            fp = question["fingerprint"]

            # Global uniqueness
            if fp in fingerprints:
                continue

            fingerprints.add(fp)

            generated.append(question)

            difficulty_counts[difficulty] += 1

            variable_counts[
                (
                    difficulty,
                    len(question["variables"])
                )
            ] += 1

            accepted += 1

            if accepted % 100 == 0:
                print(
                    f"{difficulty}: "
                    f"{accepted}/{target}"
                )

    # Final count check
    if len(generated) != total:
        raise RuntimeError(
            f"Expected {total}, "
            f"generated {len(generated)}"
        )

    # Write JSONL
    with output_file.open(
        "w",
        encoding="utf-8"
    ) as f:

        for question in generated:
            f.write(
                json.dumps(
                    question,
                    ensure_ascii=False,
                    sort_keys=True
                )
                + "\n"
            )

    print()
    print("=" * 70)
    print("MATHEMATICAL EQUATION PRODUCTION BANK")
    print("=" * 70)

    print(f"Total questions: {len(generated)}")

    print("\nDifficulty:")
    for difficulty in [
        "easy",
        "medium",
        "hard"
    ]:
        print(
            f"  {difficulty}: "
            f"{difficulty_counts[difficulty]}"
        )

    print("\nVariables:")

    for key, count in sorted(
        variable_counts.items()
    ):
        print(
            f"  {key[0]} -> "
            f"{key[1]} variables: "
            f"{count}"
        )

    print(
        f"\nUnique fingerprints: "
        f"{len(fingerprints)}"
    )

    print(f"Output: {output_file}")

    print("=" * 70)
    print("STATUS: PASS")
    print("=" * 70)

    return generated


if __name__ == "__main__":
    generate_bank()
