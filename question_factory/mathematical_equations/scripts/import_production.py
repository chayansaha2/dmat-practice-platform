from __future__ import annotations

import json
import os
from pathlib import Path
from collections import Counter

from dotenv import load_dotenv
from supabase import create_client

from question_factory.mathematical_equations.bank_generator import (
    build_question,
)


ROOT = Path(__file__).resolve().parents[3]

import sys

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SECRET_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "SUPABASE_URL or SUPABASE_SECRET_KEY missing"
    )

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_KEY,
)

INPUT_FILE = (
    ROOT
    / "question_factory"
    / "mathematical_equations"
    / "data"
    / "mathematical_equation_production_5000.jsonl"
)

BATCH_SIZE = 100

TARGETS = {
    "easy": 1700,
    "medium": 1700,
    "hard": 1600,
}


def prepare_question(q):
    return {
        "category": "mathematical_equation",
        "subtopic": "system_of_equations",
        "difficulty": q["difficulty"],
        "question_text": q["question_text"],
        "question_data": {
            "equations": q["equations"],
            "variables": q["variables"],
            "coefficients": q["coefficients"],
            "variable_count": len(q["variables"]),
        },
        "options": q["options"],
        "correct_answer": q["correct_answer"],
        "answer_data": {
            "solution": q["solution"],
            "variables": q["variables"],
        },
        "explanation": q["explanation"],
        "solution_data": q["solution_data"],
        "fingerprint": q["fingerprint"],
        "validation_status": "verified",
        "source_type": "original",
        "is_active": True,
    }


def get_existing_math():
    response = (
        supabase
        .table("questions")
        .select(
            "id,fingerprint,difficulty,is_active"
        )
        .eq(
            "category",
            "mathematical_equation"
        )
        .execute()
    )

    return response.data or []


def insert_batch(batch):
    if not batch:
        return

    (
        supabase
        .table("questions")
        .insert(batch)
        .execute()
    )


def main():

    print("=" * 70)
    print("SAFE MATHEMATICAL EQUATION IMPORT")
    print("=" * 70)

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            INPUT_FILE
        )

    existing = get_existing_math()

    existing_fingerprints = {
        row["fingerprint"]
        for row in existing
        if row.get("fingerprint")
    }

    existing_active = [
        row
        for row in existing
        if row.get("is_active") is True
    ]

    active_by_difficulty = Counter(
        row["difficulty"]
        for row in existing_active
    )

    print(
        f"Existing Math rows: {len(existing)}"
    )

    print(
        f"Existing active rows: "
        f"{len(existing_active)}"
    )

    print(
        f"Existing fingerprints: "
        f"{len(existing_fingerprints)}"
    )

    print("\nExisting active difficulty:")
    for d in TARGETS:
        print(
            f"  {d}: "
            f"{active_by_difficulty[d]}"
        )

    # ---------------------------------------------------------
    # Load production bank
    # ---------------------------------------------------------

    production = []

    with INPUT_FILE.open(
        "r",
        encoding="utf-8"
    ) as f:

        for line in f:

            if line.strip():
                production.append(
                    json.loads(line)
                )

    if len(production) != 5000:
        raise RuntimeError(
            f"Expected 5000 production questions, "
            f"got {len(production)}"
        )

    # ---------------------------------------------------------
    # Select questions that don't already exist
    # ---------------------------------------------------------

    selected = []
    selected_fingerprints = set()

    skipped_collisions = Counter()

    for q in production:

        fp = q["fingerprint"]
        difficulty = q["difficulty"]

        if fp in existing_fingerprints:
            skipped_collisions[difficulty] += 1
            continue

        if fp in selected_fingerprints:
            continue

        # Don't exceed target for any difficulty.
        if (
            active_by_difficulty[difficulty]
            + sum(
                1
                for x in selected
                if x["difficulty"] == difficulty
            )
            >= TARGETS[difficulty]
        ):
            continue

        selected.append(q)
        selected_fingerprints.add(fp)

    print("\nProduction collisions skipped:")

    for d in TARGETS:
        print(
            f"  {d}: "
            f"{skipped_collisions[d]}"
        )

    # ---------------------------------------------------------
    # Calculate missing questions
    # ---------------------------------------------------------

    selected_counts = Counter(
        q["difficulty"]
        for q in selected
    )

    missing = {}

    for difficulty, target in TARGETS.items():

        current = (
            active_by_difficulty[difficulty]
            + selected_counts[difficulty]
        )

        missing[difficulty] = max(
            0,
            target - current
        )

    print("\nMissing replacements:")

    for d in TARGETS:
        print(
            f"  {d}: {missing[d]}"
        )

    # ---------------------------------------------------------
    # Generate replacement questions
    # ---------------------------------------------------------

    replacement_seed = 900000

    for difficulty, needed in missing.items():

        generated = 0

        while generated < needed:

            q, reason = build_question(
                difficulty=difficulty,
                seed=replacement_seed,
            )

            replacement_seed += 1

            if q is None:
                continue

            fp = q["fingerprint"]

            if fp in existing_fingerprints:
                continue

            if fp in selected_fingerprints:
                continue

            selected.append(q)
            selected_fingerprints.add(fp)

            generated += 1

            if generated % 100 == 0:
                print(
                    f"Replacement {difficulty}: "
                    f"{generated}/{needed}"
                )

    # ---------------------------------------------------------
    # Final pre-import validation
    # ---------------------------------------------------------

    final_counts = Counter(
        q["difficulty"]
        for q in selected
    )

    for difficulty, target in TARGETS.items():

        expected_new = (
            target
            - active_by_difficulty[difficulty]
        )

        if final_counts[difficulty] != expected_new:
            raise RuntimeError(
                f"{difficulty}: expected "
                f"{expected_new} new questions, "
                f"got {final_counts[difficulty]}"
            )

    if len(selected) != 5000 - len(existing_active):
        raise RuntimeError(
            "Final new-question count is incorrect"
        )

    print("\nFinal import payload:")
    print(
        f"  New questions: {len(selected)}"
    )

    for d in TARGETS:
        print(
            f"  {d}: {final_counts[d]}"
        )

    # ---------------------------------------------------------
    # Prepare DB records
    # ---------------------------------------------------------

    records = [
        prepare_question(q)
        for q in selected
    ]

    # ---------------------------------------------------------
    # Batch import
    # ---------------------------------------------------------

    inserted = 0

    print("\nStarting import...")

    for start in range(
        0,
        len(records),
        BATCH_SIZE
    ):

        batch = records[
            start:start + BATCH_SIZE
        ]

        insert_batch(batch)

        inserted += len(batch)

        print(
            f"Imported new: "
            f"{inserted}/{len(records)}"
        )

    # ---------------------------------------------------------
    # Final database verification
    # ---------------------------------------------------------

    final_rows = get_existing_math()

    total = len(final_rows)

    active = sum(
        1
        for row in final_rows
        if row.get("is_active") is True
    )

    inactive = sum(
        1
        for row in final_rows
        if row.get("is_active") is False
    )

    final_active_counts = Counter(
        row["difficulty"]
        for row in final_rows
        if row.get("is_active") is True
    )

    print()
    print("=" * 70)
    print("FINAL DATABASE VERIFICATION")
    print("=" * 70)

    print(f"Total:    {total}")
    print(f"Active:   {active}")
    print(f"Inactive: {inactive}")

    print("\nActive difficulty:")
    for d in TARGETS:
        print(
            f"  {d}: "
            f"{final_active_counts[d]}"
        )

    assert total == 5060
    assert active == 5000
    assert inactive == 60

    for d, target in TARGETS.items():
        assert (
            final_active_counts[d]
            == target
        )

    print()
    print("STATUS: PASS")
    print("=" * 70)


if __name__ == "__main__":
    main()
