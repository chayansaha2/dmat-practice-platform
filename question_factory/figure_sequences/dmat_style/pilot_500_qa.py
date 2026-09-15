from dmat_style_factory import generate_question
from collections import Counter
import json
from pathlib import Path


TARGETS = {
    "easy": 170,
    "medium": 170,
    "hard": 160,
}

questions = []

print("=" * 70)
print("500-QUESTION PRODUCTION PILOT")
print("=" * 70)

# =========================================================
# GENERATE
# =========================================================

for difficulty, count in TARGETS.items():

    print(f"\nGenerating {count} {difficulty} questions...")

    for i in range(count):

        seed = (
            202609180000
            + ["easy", "medium", "hard"].index(difficulty) * 100000
            + i
        )

        q = generate_question(
            seed=seed,
            difficulty=difficulty,
        )

        questions.append(q)

        if (i + 1) % 25 == 0:
            print(
                f"  {i + 1}/{count}"
            )


print()
print("=" * 70)
print("BASIC VALIDATION")
print("=" * 70)


errors = []
warnings = []


# =========================================================
# TOTAL
# =========================================================

if len(questions) != 500:

    errors.append(
        f"Expected 500 questions, got {len(questions)}"
    )


# =========================================================
# DIFFICULTY
# =========================================================

difficulty_counts = Counter(
    q["difficulty"]
    for q in questions
)

print(
    "Difficulty:",
    difficulty_counts
)

if difficulty_counts != Counter(TARGETS):

    errors.append(
        "Difficulty distribution mismatch"
    )


# =========================================================
# FINGERPRINT UNIQUENESS
# =========================================================

fingerprints = [
    q["fingerprint"]
    for q in questions
]

unique_fingerprints = len(
    set(fingerprints)
)

print(
    "Unique fingerprints:",
    unique_fingerprints,
    "/ 500"
)

if unique_fingerprints != 500:

    errors.append(
        "Duplicate fingerprints detected"
    )


# =========================================================
# STRUCTURAL SIGNATURE
# =========================================================

def structural_signature(q):

    return tuple(
        tuple(
            (
                f["x"],
                f["y"],
                f["shape"],
                f["rotation"],
            )
            for f in frame
        )
        for frame in q["sequence_figures"]
    )


structural_signatures = [
    structural_signature(q)
    for q in questions
]

unique_structures = len(
    set(structural_signatures)
)

print(
    "Unique structures:",
    unique_structures,
    "/ 500"
)

if unique_structures != 500:

    warnings.append(
        f"{500 - unique_structures} structural duplicates"
    )


# =========================================================
# FRAME VALIDATION
# =========================================================

for i, q in enumerate(
    questions,
    1,
):

    frames = q.get(
        "sequence_figures",
        [],
    )

    if len(frames) != 6:

        errors.append(
            f"Q{i:03d}: not 6 frames"
        )

        continue

    if len(
        q.get(
            "observed_matrices",
            [],
        )
    ) != 4:

        errors.append(
            f"Q{i:03d}: observed != 4"
        )

    if len(
        q.get(
            "future_matrices",
            [],
        )
    ) != 2:

        errors.append(
            f"Q{i:03d}: future != 2"
        )


# =========================================================
# COLLISION / BOUNDARY
# =========================================================

for i, q in enumerate(
    questions,
    1,
):

    for frame_number, frame in enumerate(
        q["sequence_figures"],
        1,
    ):

        positions = [
            (f["x"], f["y"])
            for f in frame
        ]

        if len(positions) != len(
            set(positions)
        ):

            errors.append(
                f"Q{i:03d} frame {frame_number}: "
                "overlap"
            )

        for f in frame:

            if not (
                0 <= f["x"] < 5
                and 0 <= f["y"] < 5
            ):

                errors.append(
                    f"Q{i:03d} frame {frame_number}: "
                    "out of bounds"
                )


# =========================================================
# OPTION VALIDATION
# =========================================================

for i, q in enumerate(
    questions,
    1,
):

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

        errors.append(
            f"Q{i:03d}: options != A-D"
        )

    if q.get(
        "correct_answer"
    ) not in {
        "A",
        "B",
        "C",
        "D",
    }:

        errors.append(
            f"Q{i:03d}: invalid answer"
        )

    option_signatures = []

    for letter in [
        "A",
        "B",
        "C",
        "D",
    ]:

        option = options.get(letter)

        if not option:
            errors.append(
                f"Q{i:03d}: missing option {letter}"
            )
            continue

        option_signatures.append(
            (
                option.get("matrix_5"),
                option.get("matrix_6"),
            )
        )

    if len(option_signatures) != len(
        set(option_signatures)
    ):

        errors.append(
            f"Q{i:03d}: duplicate options"
        )


# =========================================================
# COLOUR-ONLY DETECTION
# =========================================================

colour_only = []

for i, q in enumerate(
    questions,
    1,
):

    frames = q[
        "sequence_figures"
    ]

    no_colour = []

    with_colour = []

    for frame in frames:

        nc = []
        wc = []

        for f in frame:

            nc.append(
                (
                    f["x"],
                    f["y"],
                    f["shape"],
                    f["rotation"],
                )
            )

            wc.append(
                (
                    f["x"],
                    f["y"],
                    f["shape"],
                    f["rotation"],
                    f["colour"],
                )
            )

        no_colour.append(
            tuple(nc)
        )

        with_colour.append(
            tuple(wc)
        )

    if (
        len(set(no_colour)) == 1
        and len(set(with_colour)) > 1
    ):

        colour_only.append(i)


print(
    "Colour-only questions:",
    len(colour_only)
)

if colour_only:

    warnings.append(
        f"{len(colour_only)} colour-only questions"
    )


# =========================================================
# HARD COMPLEXITY
# =========================================================

hard_questions = [
    q
    for q in questions
    if q["difficulty"] == "hard"
]

hard_complexity = Counter(
    len(q["rules"])
    for q in hard_questions
)

print(
    "Hard rule complexity:",
    hard_complexity
)

hard_below_three = [
    i + 1
    for i, q in enumerate(questions)
    if q["difficulty"] == "hard"
    and len(q["rules"]) < 3
]

if hard_below_three:

    errors.append(
        f"{len(hard_below_three)} hard questions "
        "have fewer than 3 rules"
    )


# =========================================================
# RULE DIVERSITY
# =========================================================

rule_usage = Counter()
rule_combinations = Counter()

for q in questions:

    rules = tuple(
        r["kind"]
        for r in q["rules"]
    )

    rule_combinations[rules] += 1

    for rule in rules:
        rule_usage[rule] += 1


# =========================================================
# ANSWER DISTRIBUTION
# =========================================================

answer_distribution = Counter(
    q["correct_answer"]
    for q in questions
)

print(
    "Answer distribution:",
    answer_distribution
)


# =========================================================
# FIGURE COUNTS
# =========================================================

figure_counts = Counter(
    q["figure_count"]
    for q in questions
)

print(
    "Figure counts:",
    figure_counts
)


# =========================================================
# RULE COMBINATION DIVERSITY
# =========================================================

print(
    "Unique rule combinations:",
    len(rule_combinations)
)

if len(rule_combinations) < 15:

    warnings.append(
        "Low rule-combination diversity"
    )


# =========================================================
# REPORT
# =========================================================

report = {
    "total": len(questions),

    "difficulty": dict(
        difficulty_counts
    ),

    "figure_counts": dict(
        figure_counts
    ),

    "answer_distribution": dict(
        answer_distribution
    ),

    "unique_fingerprints":
        unique_fingerprints,

    "unique_structures":
        unique_structures,

    "colour_only_questions":
        len(colour_only),

    "hard_complexity":
        dict(hard_complexity),

    "hard_below_three":
        len(hard_below_three),

    "rule_usage":
        dict(rule_usage),

    "unique_rule_combinations":
        len(rule_combinations),

    "errors":
        errors,

    "warnings":
        warnings,
}


Path(
    "pilot_500_report.json"
).write_text(
    json.dumps(
        report,
        indent=2,
    ),
    encoding="utf-8",
)


# =========================================================
# FINAL RESULT
# =========================================================

print()
print("=" * 70)
print("500-QUESTION PILOT RESULT")
print("=" * 70)

print(
    "Errors:",
    len(errors)
)

print(
    "Warnings:",
    len(warnings)
)

for error in errors[:20]:
    print(
        "  ❌",
        error
    )

for warning in warnings[:20]:
    print(
        "  ⚠️",
        warning
    )

print()

if not errors:

    print(
        "STATUS: PASS"
    )

else:

    print(
        "STATUS: FAIL"
    )

print("=" * 70)

print()
print(
    "Report saved:",
    "pilot_500_report.json"
)
