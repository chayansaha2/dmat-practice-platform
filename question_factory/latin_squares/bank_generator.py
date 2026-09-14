from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from pipeline import build_question


OUTPUT = Path(
    "data/latin_square_bank.jsonl"
)


DIFFICULTY_TARGETS = {
    "easy": 0.34,
    "medium": 0.34,
    "hard": 0.32,
}


CONFIGURATIONS = {
    "easy": [
        (4, 1),
        (4, 2),
        (5, 1),
        (5, 2),
    ],

    "medium": [
        (5, 2),
        (5, 3),
        (6, 2),
        (6, 3),
        (6, 4),
    ],

    "hard": [
        (6, 3),
        (6, 4),
        (6, 5),
        (7, 2),
        (7, 3),
        (7, 4),
        (7, 5),
        (7, 6),
    ],
}


def make_targets(total: int) -> dict:

    easy = round(
        total * DIFFICULTY_TARGETS["easy"]
    )

    medium = round(
        total * DIFFICULTY_TARGETS["medium"]
    )

    hard = total - easy - medium

    return {
        "easy": easy,
        "medium": medium,
        "hard": hard,
    }


def generate_bank(
    target: int,
    seed: int,
    reset: bool = True
):

    rng = random.Random(seed)

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if reset and OUTPUT.exists():
        OUTPUT.unlink()

    targets = make_targets(target)

    counts = {
        "easy": 0,
        "medium": 0,
        "hard": 0,
    }

    exact_seen = set()
    structural_seen = set()
    answer_seen = set()

    rejected = 0
    attempts = 0

    with OUTPUT.open(
        "a",
        encoding="utf-8"
    ) as file:

        while sum(counts.values()) < target:

            attempts += 1

            difficulty = next(
                d
                for d in [
                    "easy",
                    "medium",
                    "hard"
                ]
                if counts[d] < targets[d]
            )

            configurations = (
                CONFIGURATIONS[difficulty]
            )

            size, missing_count = rng.choice(
                configurations
            )

            removal_modes = [
                "random",
                "spread",
                "cluster",
            ]

            removal_mode = rng.choice(
                removal_modes
            )

            try:

                question = build_question(
                    size=size,
                    missing_count=missing_count,
                    difficulty=difficulty,
                    rng=rng,
                    seed=seed + attempts,
                    removal_mode=removal_mode
                )

                exact = question[
                    "fingerprint"
                ]

                structural = question[
                    "structural_fingerprint"
                ]

                answer_fp = question[
                    "answer_fingerprint"
                ]

                if exact in exact_seen:
                    rejected += 1
                    continue

                if structural in structural_seen:
                    rejected += 1
                    continue

                # Prevent excessive repetition of
                # identical answer structures.
                if answer_fp in answer_seen:
                    rejected += 1
                    continue

                exact_seen.add(exact)
                structural_seen.add(
                    structural
                )
                answer_seen.add(
                    answer_fp
                )

                file.write(
                    json.dumps(
                        question,
                        ensure_ascii=False
                    ) + "\n"
                )

                counts[difficulty] += 1

                completed = sum(
                    counts.values()
                )

                if completed % 25 == 0:

                    print(
                        f"Progress: "
                        f"{completed}/{target} | "
                        f"Easy={counts['easy']} "
                        f"Medium={counts['medium']} "
                        f"Hard={counts['hard']} | "
                        f"Rejected={rejected}"
                    )

            except Exception:

                rejected += 1

                # Safety against impossible configurations.
                if attempts > target * 10000:
                    raise RuntimeError(
                        "Generation exceeded safe attempt limit."
                    )

    print("\nGeneration complete.")
    print(f"Total: {sum(counts.values())}")
    print(f"Easy: {counts['easy']}")
    print(f"Medium: {counts['medium']}")
    print(f"Hard: {counts['hard']}")
    print(f"Rejected: {rejected}")
    print(
        f"Exact unique: {len(exact_seen)}"
    )
    print(
        f"Structural unique: "
        f"{len(structural_seen)}"
    )
    print(
        f"Answer unique: "
        f"{len(answer_seen)}"
    )
    print(f"Output: {OUTPUT}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--target",
        type=int,
        default=100
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=20260914
    )

    parser.add_argument(
        "--no-reset",
        action="store_true"
    )

    args = parser.parse_args()

    generate_bank(
        target=args.target,
        seed=args.seed,
        reset=not args.no_reset
    )
