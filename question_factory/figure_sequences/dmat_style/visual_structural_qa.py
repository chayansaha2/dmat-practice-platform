from dmat_style_factory import generate_question
from collections import Counter
from difflib import SequenceMatcher
import json
from pathlib import Path


TOTAL = 100

TARGETS = {
    "easy": 35,
    "medium": 35,
    "hard": 30,
}

questions = []


# =========================================================
# GENERATE
# =========================================================

print("=" * 70)
print("GENERATING 100 QUESTIONS FOR VISUAL / STRUCTURAL QA")
print("=" * 70)

for difficulty, count in TARGETS.items():

    for i in range(count):

        seed = (
            202609170000
            + ["easy", "medium", "hard"].index(difficulty) * 10000
            + i
        )

        q = generate_question(
            seed=seed,
            difficulty=difficulty,
        )

        questions.append(q)

        print(
            f"\rGenerated: {len(questions):03d}/100",
            end="",
            flush=True,
        )

print("\n")


# =========================================================
# BASIC QA
# =========================================================

errors = []
warnings = []

# ---- Total ----

if len(questions) != TOTAL:
    errors.append(
        f"Expected {TOTAL} questions, got {len(questions)}"
    )


# ---- Difficulty ----

difficulty_counts = Counter(
    q["difficulty"]
    for q in questions
)

if difficulty_counts != Counter(TARGETS):
    errors.append(
        f"Difficulty mismatch: {difficulty_counts}"
    )


# ---- Fingerprints ----

fingerprints = [
    q["fingerprint"]
    for q in questions
]

duplicate_fingerprints = [
    fp
    for fp, count in Counter(fingerprints).items()
    if count > 1
]

if duplicate_fingerprints:
    errors.append(
        f"Duplicate fingerprints: {len(duplicate_fingerprints)}"
    )


# =========================================================
# FRAME VALIDATION
# =========================================================

for index, q in enumerate(questions, 1):

    sequence = q.get("sequence_figures", [])

    if len(sequence) != 6:

        errors.append(
            f"Q{index:03d}: expected 6 frames, got {len(sequence)}"
        )

        continue

    # Four observed + two future.
    if len(q.get("observed_matrices", [])) != 4:

        errors.append(
            f"Q{index:03d}: observed matrices != 4"
        )

    if len(q.get("future_matrices", [])) != 2:

        errors.append(
            f"Q{index:03d}: future matrices != 2"
        )


# =========================================================
# FIGURE POSITION / COLLISION QA
# =========================================================

for index, q in enumerate(questions, 1):

    for frame_index, frame in enumerate(
        q.get("sequence_figures", []),
        1,
    ):

        positions = [
            (f["x"], f["y"])
            for f in frame
        ]

        if len(positions) != len(set(positions)):

            errors.append(
                f"Q{index:03d} "
                f"Frame {frame_index}: overlapping figures"
            )

        for f in frame:

            if not (
                0 <= f["x"] < 5
                and 0 <= f["y"] < 5
            ):

                errors.append(
                    f"Q{index:03d} "
                    f"Frame {frame_index}: "
                    f"figure outside 5x5 grid"
                )


# =========================================================
# OPTION QA
# =========================================================

for index, q in enumerate(questions, 1):

    options = q.get("options", {})

    if set(options.keys()) != {
        "A",
        "B",
        "C",
        "D",
    }:

        errors.append(
            f"Q{index:03d}: options are not exactly A-D"
        )

    if q.get("correct_answer") not in {
        "A",
        "B",
        "C",
        "D",
    }:

        errors.append(
            f"Q{index:03d}: invalid correct answer "
            f"{q.get('correct_answer')}"
        )

    option_keys = []

    for letter in ["A", "B", "C", "D"]:

        option = options.get(letter)

        if not option:
            continue

        option_keys.append(
            (
                option.get("matrix_5"),
                option.get("matrix_6"),
            )
        )

    if len(option_keys) != len(set(option_keys)):

        errors.append(
            f"Q{index:03d}: duplicate answer options"
        )


# =========================================================
# STRUCTURAL SEQUENCE SIGNATURE
# =========================================================

def structure_signature(q):

    frames = q["sequence_figures"]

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
        for frame in frames
    )


structural_signatures = [
    structure_signature(q)
    for q in questions
]

structural_counts = Counter(
    structural_signatures
)

structural_duplicates = [
    sig
    for sig, count in structural_counts.items()
    if count > 1
]

if structural_duplicates:

    warnings.append(
        "Structural duplicate sequences: "
        f"{len(structural_duplicates)}"
    )


# =========================================================
# COLOUR-ONLY PATTERN DETECTION
# =========================================================

colour_only_questions = []


for index, q in enumerate(questions, 1):

    frames = q["sequence_figures"]

    full = []
    no_colour = []

    for frame in frames:

        full_frame = []
        no_colour_frame = []

        for f in frame:

            full_frame.append(
                (
                    f["x"],
                    f["y"],
                    f["shape"],
                    f["rotation"],
                    f["colour"],
                )
            )

            no_colour_frame.append(
                (
                    f["x"],
                    f["y"],
                    f["shape"],
                    f["rotation"],
                )
            )

        full.append(tuple(full_frame))
        no_colour.append(tuple(no_colour_frame))

    # If ignoring colour makes every frame identical,
    # the question depends only on colour.
    if len(set(no_colour)) == 1 and len(set(full)) > 1:

        colour_only_questions.append(index)


if colour_only_questions:

    warnings.append(
        "Colour-only questions: "
        f"{len(colour_only_questions)}"
    )


# =========================================================
# HARD DIFFICULTY QA
# =========================================================

hard_questions = [
    q
    for q in questions
    if q["difficulty"] == "hard"
]

hard_rule_counts = Counter(
    len(q.get("rules", []))
    for q in hard_questions
)

hard_low_complexity = [
    i + 1
    for i, q in enumerate(questions)
    if q["difficulty"] == "hard"
    and len(q.get("rules", [])) < 3
]

if hard_low_complexity:

    warnings.append(
        "Hard questions with fewer than 3 rules: "
        f"{len(hard_low_complexity)}"
    )


# =========================================================
# RULE DIVERSITY
# =========================================================

rule_usage = Counter()

rule_combinations = Counter()

for q in questions:

    rules = tuple(
        r["kind"]
        for r in q.get("rules", [])
    )

    rule_combinations[rules] += 1

    for rule in rules:
        rule_usage[rule] += 1


# =========================================================
# FIGURE COUNT
# =========================================================

figure_counts = Counter(
    q["figure_count"]
    for q in questions
)


# =========================================================
# ANSWER BALANCE
# =========================================================

answer_distribution = Counter(
    q["correct_answer"]
    for q in questions
)


# =========================================================
# MEANINGFUL VISUAL / TRAJECTORY SIMILARITY
# =========================================================

def visual_signature(q):

    frames = q["sequence_figures"]

    signature = []

    for frame in frames:

        frame_signature = []

        for f in frame:

            frame_signature.append(
                (
                    f["x"],
                    f["y"],
                    f["shape"],
                    f["rotation"],
                )
            )

        frame_signature.sort()

        signature.append(
            tuple(frame_signature)
        )

    return tuple(signature)


visual_signatures = [
    visual_signature(q)
    for q in questions
]


def trajectory_similarity(sig_a, sig_b):

    # Different object counts are visually meaningfully different.
    if any(
        len(a) != len(b)
        for a, b in zip(sig_a, sig_b)
    ):
        return 0.0

    matches = 0
    total = 0

    for frame_a, frame_b in zip(
        sig_a,
        sig_b,
    ):

        total += len(frame_a)

        for fa in frame_a:

            best = 0

            for fb in frame_b:

                score = 0

                # Same position
                if fa[0] == fb[0] and fa[1] == fb[1]:
                    score += 1

                # Same shape
                if fa[2] == fb[2]:
                    score += 1

                # Same rotation
                if fa[3] == fb[3]:
                    score += 1

                best = max(best, score)

            matches += best / 3.0

    if total == 0:
        return 0.0

    return matches / total


near_duplicates = []

for i in range(len(questions)):

    for j in range(i + 1, len(questions)):

        similarity = trajectory_similarity(
            visual_signatures[i],
            visual_signatures[j],
        )

        if similarity >= 0.90:

            near_duplicates.append(
                (
                    i + 1,
                    j + 1,
                    round(similarity, 4),
                )
            )


if near_duplicates:

    warnings.append(
        "High trajectory similarity pairs: "
        f"{len(near_duplicates)}"
    )
# =========================================================
# REPORT
# =========================================================

report = {
    "total": len(questions),

    "difficulty": dict(difficulty_counts),

    "figure_counts": dict(figure_counts),

    "answer_distribution": dict(
        answer_distribution
    ),

    "unique_fingerprints": len(
        set(fingerprints)
    ),

    "structural_unique": len(
        structural_counts
    ),

    "structural_duplicate_groups": len(
        structural_duplicates
    ),

    "colour_only_questions": len(
        colour_only_questions
    ),

    "hard_rule_counts": dict(
        hard_rule_counts
    ),

    "hard_low_complexity": len(
        hard_low_complexity
    ),

    "rule_usage": dict(
        rule_usage
    ),

    "rule_combinations": {
        " + ".join(k): v
        for k, v in rule_combinations.items()
    },

    "near_visual_duplicates": near_duplicates,

    "errors": errors,

    "warnings": warnings,
}


Path(
    "visual_structural_qa_report.json"
).write_text(
    json.dumps(
        report,
        indent=2,
    ),
    encoding="utf-8",
)


# =========================================================
# PRINT
# =========================================================

print("=" * 70)
print("VISUAL / STRUCTURAL QA")
print("=" * 70)

print()
print("TOTAL QUESTIONS:")
print(" ", len(questions))

print()
print("DIFFICULTY:")
for k, v in difficulty_counts.items():
    print(f"  {k:8} {v}")

print()
print("FIGURE COUNTS:")
for k, v in sorted(figure_counts.items()):
    print(f"  {k} figures: {v}")

print()
print("ANSWER DISTRIBUTION:")
for k in ["A", "B", "C", "D"]:
    print(
        f"  {k}: {answer_distribution.get(k, 0)}"
    )

print()
print("FINGERPRINT UNIQUE:")
print(
    f"  {len(set(fingerprints))} / {len(questions)}"
)

print()
print("STRUCTURAL UNIQUE:")
print(
    f"  {len(structural_counts)} / {len(questions)}"
)

print()
print("COLOUR-ONLY QUESTIONS:")
print(
    f"  {len(colour_only_questions)}"
)

print()
print("HARD RULE COMPLEXITY:")
for k, v in sorted(hard_rule_counts.items()):
    print(
        f"  {k} rules: {v}"
    )

print()
print("RULE USAGE:")

for rule, count in rule_usage.most_common():
    print(
        f"  {rule:30} {count}"
    )

print()
print("HIGH VISUAL SIMILARITY:")
print(
    f"  {len(near_duplicates)} pairs"
)

if near_duplicates:

    for pair in near_duplicates[:20]:

        print(
            f"  Q{pair[0]:03d} <-> "
            f"Q{pair[1]:03d} "
            f"similarity={pair[2]}"
        )

print()
print("ERRORS:", len(errors))

for error in errors[:20]:
    print("  ❌", error)

print()
print("WARNINGS:", len(warnings))

for warning in warnings:
    print("  ⚠️", warning)

print()
print("=" * 70)

if not errors:
    print("STRUCTURAL STATUS: PASS")
else:
    print("STRUCTURAL STATUS: FAIL")

print("=" * 70)

print()
print(
    "Report saved to: "
    "visual_structural_qa_report.json"
)
