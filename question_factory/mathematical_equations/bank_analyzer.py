from __future__ import annotations

import argparse
import json
from pathlib import Path
from collections import Counter


def load_bank(path):
    with path.open("r", encoding="utf-8") as f:
        return [
            json.loads(line)
            for line in f
            if line.strip()
        ]


def analyze(path):
    questions = load_bank(path)

    print("=" * 70)
    print("MATHEMATICAL EQUATION BANK — ANALYZER")
    print("=" * 70)

    print(f"Questions: {len(questions)}")

    if not questions:
        print("[FAIL] Empty bank")
        return 1

    difficulty = Counter(
        q.get("difficulty")
        for q in questions
    )

    print()
    print("Difficulty:")
    for d in ["easy", "medium", "hard"]:
        print(f"  {d:8}: {difficulty[d]}")

    fingerprints = [
        q.get("fingerprint")
        for q in questions
    ]

    duplicates = (
        len(fingerprints)
        - len(set(fingerprints))
    )

    invalid = 0

    for q in questions:

        if q.get("validation_status") != "verified":
            invalid += 1

        if len(q.get("options", {})) != 4:
            invalid += 1

        if q.get("correct_answer") not in {
            "A", "B", "C", "D"
        }:
            invalid += 1

    print()
    print(f"Duplicate fingerprints: {duplicates}")
    print(f"Invalid questions: {invalid}")

    if duplicates == 0 and invalid == 0:
        print()
        print("[PASS] Bank analysis successful.")
        return 0

    print()
    print("[FAIL] Bank analysis found problems.")
    return 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bank", required=True)

    args = parser.parse_args()

    return analyze(Path(args.bank))


if __name__ == "__main__":
    raise SystemExit(main())
