from __future__ import annotations

import argparse
import json
from pathlib import Path

from pipeline import build_question
from uniqueness import fingerprint


BASE = Path(__file__).resolve().parent
DEFAULT_OUTPUT = BASE / "data" / "mathematical_equation_bank.jsonl"


def generate_bank(target, output, seed):
    output.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    easy = target * 34 // 100
    medium = target * 34 // 100
    hard = target - easy - medium

    targets = {
        "easy": easy,
        "medium": medium,
        "hard": hard
    }

    counts = {
        "easy": 0,
        "medium": 0,
        "hard": 0
    }

    fingerprints = set()

    accepted = 0
    rejected = 0
    attempt = 0

    with output.open("w", encoding="utf-8") as f:

        while accepted < target:

            difficulty = next(
                d for d in ["easy", "medium", "hard"]
                if counts[d] < targets[d]
            )

            attempt += 1

            question, reason = build_question(
                difficulty,
                seed + attempt
            )

            if question is None:
                rejected += 1
                continue

            fp = fingerprint(question)

            if fp in fingerprints:
                rejected += 1
                continue

            fingerprints.add(fp)

            f.write(
                json.dumps(
                    question,
                    ensure_ascii=False
                ) + "\n"
            )

            counts[difficulty] += 1
            accepted += 1

            if accepted % 25 == 0 or accepted == target:
                print(
                    f"Progress: {accepted}/{target} "
                    f"| rejected={rejected}"
                )

    print()
    print("=" * 70)
    print("MATHEMATICAL EQUATION BANK")
    print("=" * 70)
    print(f"Easy      : {counts['easy']}")
    print(f"Medium    : {counts['medium']}")
    print(f"Hard      : {counts['hard']}")
    print(f"Total     : {accepted}")
    print(f"Rejected  : {rejected}")
    print(f"Output    : {output}")
    print("=" * 70)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--target",
        type=int,
        default=100
    )

    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT)
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=20260914
    )

    args = parser.parse_args()

    generate_bank(
        args.target,
        Path(args.output),
        args.seed
    )


if __name__ == "__main__":
    main()
