from dmat_style_factory import generate_question
from collections import Counter
from pathlib import Path
import json
import hashlib
import time


TARGETS = {
    "easy": 1700,
    "medium": 1700,
    "hard": 1600,
}

TOTAL = sum(TARGETS.values())

OUT = Path("figure_sequence_production_5000.jsonl")


# =========================================================
# TARGET ANSWER DISTRIBUTION
# =========================================================

# Four choices → approximately equal distribution.
ANSWER_TARGETS = {
    "A": TOTAL // 4,
    "B": TOTAL // 4,
    "C": TOTAL // 4,
    "D": TOTAL // 4,
}

# Distribute remainder.
for i, letter in enumerate(["A", "B", "C", "D"]):
    if i < TOTAL % 4:
        ANSWER_TARGETS[letter] += 1


answer_counts = Counter()

fingerprints = set()
structures = set()

questions = []

generation_errors = 0


# =========================================================
# STRUCTURAL SIGNATURE
# =========================================================

def structural_signature(q):

    return json.dumps(
        [
            [
                (
                    f["x"],
                    f["y"],
                    f["shape"],
                    f["rotation"],
                )
                for f in frame
            ]
            for frame in q["sequence_figures"]
        ],
        sort_keys=True,
    )


# =========================================================
# PRODUCTION GENERATION
# =========================================================

print("=" * 70)
print("PRODUCTION FIGURE SEQUENCE GENERATOR")
print("=" * 70)

print()
print("Target:")
print("  Easy   :", TARGETS["easy"])
print("  Medium :", TARGETS["medium"])
print("  Hard   :", TARGETS["hard"])
print("  TOTAL  :", TOTAL)

print()
print("Answer targets:")
print(" ", ANSWER_TARGETS)

print()
print("Generating...")
print()


for difficulty, target in TARGETS.items():

    accepted = 0
    attempts = 0

    print(
        f"[{difficulty.upper()}] "
        f"target={target}"
    )

    while accepted < target:

        attempts += 1

        # Large deterministic seed space.
        seed = (
            2026092000000
            + ["easy", "medium", "hard"].index(difficulty)
            * 100000000
            + attempts
        )

        try:

            q = generate_question(
                seed=seed,
                difficulty=difficulty,
            )

        except Exception:

            generation_errors += 1
            continue

        # -----------------------------------------------------
        # Basic validation
        # -----------------------------------------------------

        if q.get("category") != "figure_sequence":
            continue

        if q.get("difficulty") != difficulty:
            continue

        if len(
            q.get("sequence_figures", [])
        ) != 6:
            continue

        if len(
            q.get("observed_matrices", [])
        ) != 4:
            continue

        if len(
            q.get("future_matrices", [])
        ) != 2:
            continue

        # -----------------------------------------------------
        # Exactly four options
        # -----------------------------------------------------

        options = q.get(
            "options",
            {},
        )

        if set(options.keys()) != {
            "A",
            "B",
            "C",
            "D",
        }:
            continue

        answer = q.get(
            "correct_answer"
        )

        if answer not in {
            "A",
            "B",
            "C",
            "D",
        }:
            continue

        # -----------------------------------------------------
        # Answer balancing
        # -----------------------------------------------------

        if answer_counts[answer] >= ANSWER_TARGETS[answer]:
            continue

        # -----------------------------------------------------
        # Fingerprint uniqueness
        # -----------------------------------------------------

        fingerprint = q.get(
            "fingerprint"
        )

        if not fingerprint:
            continue

        if fingerprint in fingerprints:
            continue

        # -----------------------------------------------------
        # Structural uniqueness
        # -----------------------------------------------------

        structure = structural_signature(q)

        if structure in structures:
            continue

        # -----------------------------------------------------
        # Option uniqueness
        # -----------------------------------------------------

        option_signatures = set()

        valid_options = True

        for letter in [
            "A",
            "B",
            "C",
            "D",
        ]:

            option = options.get(letter)

            if not option:
                valid_options = False
                break

            signature = (
                option.get("matrix_5"),
                option.get("matrix_6"),
            )

            if signature in option_signatures:
                valid_options = False
                break

            option_signatures.add(signature)

        if not valid_options:
            continue

        # -----------------------------------------------------
        # Collision / boundary validation
        # -----------------------------------------------------

        valid_frames = True

        for frame in q[
            "sequence_figures"
        ]:

            positions = [
                (f["x"], f["y"])
                for f in frame
            ]

            if len(positions) != len(
                set(positions)
            ):
                valid_frames = False
                break

            for f in frame:

                if not (
                    0 <= f["x"] < 5
                    and 0 <= f["y"] < 5
                ):
                    valid_frames = False
                    break

            if not valid_frames:
                break

        if not valid_frames:
            continue

        # -----------------------------------------------------
        # Colour-only validation
        # -----------------------------------------------------

        colour_only = True

        no_colour_frames = []

        for frame in q[
            "sequence_figures"
        ]:

            frame_signature = tuple(
                (
                    f["x"],
                    f["y"],
                    f["shape"],
                    f["rotation"],
                )
                for f in frame
            )

            no_colour_frames.append(
                frame_signature
            )

        if len(
            set(no_colour_frames)
        ) > 1:
            colour_only = False

        if colour_only:
            continue

        # -----------------------------------------------------
        # Hard complexity
        # -----------------------------------------------------

        if (
            difficulty == "hard"
            and len(q.get("rules", [])) < 3
        ):
            continue

        # -----------------------------------------------------
        # Accept
        # -----------------------------------------------------

        fingerprints.add(
            fingerprint
        )

        structures.add(
            structure
        )

        answer_counts[
            answer
        ] += 1

        questions.append(q)

        accepted += 1

        if accepted % 50 == 0:

            print(
                f"  accepted "
                f"{accepted}/{target} "
                f"(attempts={attempts})"
            )

    print(
        f"  DONE: {accepted}/{target}"
    )

    print()


# =========================================================
# FINAL VALIDATION
# =========================================================

print("=" * 70)
print("FINAL PRODUCTION VALIDATION")
print("=" * 70)

errors = []


# Total

if len(questions) != TOTAL:

    errors.append(
        f"Expected {TOTAL}, got {len(questions)}"
    )


# Difficulty

difficulty_counts = Counter(
    q["difficulty"]
    for q in questions
)

if difficulty_counts != Counter(TARGETS):

    errors.append(
        f"Difficulty mismatch: "
        f"{difficulty_counts}"
    )


# Fingerprints

if len(fingerprints) != TOTAL:

    errors.append(
        "Fingerprint duplicates detected"
    )


# Structures

if len(structures) != TOTAL:

    errors.append(
        "Structural duplicates detected"
    )


# Answers

if answer_counts != Counter(
    ANSWER_TARGETS
):

    errors.append(
        f"Answer distribution mismatch: "
        f"{answer_counts}"
    )


# Options

for i, q in enumerate(
    questions,
    1,
):

    if set(q["options"]) != {
        "A",
        "B",
        "C",
        "D",
    }:

        errors.append(
            f"Q{i}: invalid options"
        )

    if q["correct_answer"] not in {
        "A",
        "B",
        "C",
        "D",
    }:

        errors.append(
            f"Q{i}: invalid answer"
        )


# =========================================================
# SAVE JSONL
# =========================================================

print()
print("Writing production JSONL...")

with OUT.open(
    "w",
    encoding="utf-8",
) as f:

    for q in questions:

        f.write(
            json.dumps(
                q,
                ensure_ascii=False,
                separators=(
                    ",",
                    ":",
                ),
            )
            + "\n"
        )


# =========================================================
# SUMMARY
# =========================================================

summary = {
    "total": len(questions),

    "difficulty": dict(
        difficulty_counts
    ),

    "answer_distribution": dict(
        answer_counts
    ),

    "unique_fingerprints":
        len(fingerprints),

    "unique_structures":
        len(structures),

    "generation_errors":
        generation_errors,

    "errors":
        errors,

    "output":
        str(OUT),
}


Path(
    "production_5000_summary.json"
).write_text(
    json.dumps(
        summary,
        indent=2,
    ),
    encoding="utf-8",
)


print()
print("=" * 70)
print("PRODUCTION RESULT")
print("=" * 70)

print(
    "Total:",
    len(questions)
)

print(
    "Difficulty:",
    difficulty_counts
)

print(
    "Answers:",
    answer_counts
)

print(
    "Unique fingerprints:",
    len(fingerprints)
)

print(
    "Unique structures:",
    len(structures)
)

print(
    "Generation errors:",
    generation_errors
)

print(
    "Validation errors:",
    len(errors)
)

if errors:

    print()
    print("ERRORS:")

    for error in errors[:50]:
        print(
            "  ❌",
            error
        )

    print()
    print("STATUS: FAIL")

else:

    print()
    print("STATUS: PASS")

print()
print(
    "Output:",
    OUT
)

print(
    "Summary:",
    "production_5000_summary.json"
)

print("=" * 70)
