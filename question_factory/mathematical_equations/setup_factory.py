from pathlib import Path

BASE = Path(__file__).resolve().parent

files = {

"equation_generator.py": r'''
from __future__ import annotations
import random

VARIABLE_SETS = [
    ["A", "B"], ["X", "Y"], ["P", "Q"],
    ["M", "N"], ["C", "D"]
]

def format_equation(a, b, c, v1, v2):
    if a == 1:
        left = v1
    elif a == -1:
        left = f"-{v1}"
    else:
        left = f"{a}{v1}"

    if b > 0:
        if b == 1:
            left += f" + {v2}"
        else:
            left += f" + {b}{v2}"
    elif b < 0:
        if b == -1:
            left += f" - {v2}"
        else:
            left += f" - {abs(b)}{v2}"

    return f"{left} = {c}"


def generate_question(difficulty="easy", seed=None):
    if difficulty not in {"easy", "medium", "hard"}:
        raise ValueError("Invalid difficulty")

    rng = random.Random(seed)

    v1, v2 = rng.choice(VARIABLE_SETS)

    x = rng.randint(1, 20)
    y = rng.randint(1, 20)

    if difficulty == "easy":
        choices = [
            (1, 1), (1, 2), (2, 1),
            (1, 3), (3, 1)
        ]

        a1, b1 = rng.choice(choices)

        while True:
            a2, b2 = rng.choice(choices)
            if a1 * b2 != a2 * b1:
                break

    elif difficulty == "medium":
        a1 = rng.randint(1, 8)
        b1 = rng.randint(1, 8)

        while True:
            a2 = rng.randint(1, 8)
            b2 = rng.randint(1, 8)
            if a1 * b2 != a2 * b1:
                break

    else:
        a1 = rng.randint(-9, 9)
        b1 = rng.randint(-9, 9)

        while a1 == 0 and b1 == 0:
            a1 = rng.randint(-9, 9)
            b1 = rng.randint(-9, 9)

        while True:
            a2 = rng.randint(-9, 9)
            b2 = rng.randint(-9, 9)

            if (a2 != 0 or b2 != 0) and a1 * b2 != a2 * b1:
                break

    c1 = a1 * x + b1 * y
    c2 = a2 * x + b2 * y

    return {
        "equations": [
            format_equation(a1, b1, c1, v1, v2),
            format_equation(a2, b2, c2, v1, v2)
        ],
        "variables": [v1, v2],
        "solution": {
            v1: x,
            v2: y
        },
        "coefficients": [
            [a1, b1, c1],
            [a2, b2, c2]
        ],
        "difficulty": difficulty
    }
''',

"equation_solver.py": r'''
import sympy as sp


def solve_system(coefficients, variables):
    x, y = sp.symbols("x y")

    a1, b1, c1 = coefficients[0]
    a2, b2, c2 = coefficients[1]

    equations = [
        sp.Eq(a1*x + b1*y, c1),
        sp.Eq(a2*x + b2*y, c2)
    ]

    solutions = sp.solve(
        equations,
        [x, y],
        dict=True
    )

    if len(solutions) != 1:
        return None

    result = solutions[0]

    if x not in result or y not in result:
        return None

    return {
        variables[0]: int(result[x]),
        variables[1]: int(result[y])
    }


def verify_solution(coefficients, variables, expected):
    solved = solve_system(coefficients, variables)
    return solved == expected
''',

"equation_validator.py": r'''
from equation_solver import verify_solution


def validate_question(question):
    required = [
        "equations",
        "variables",
        "solution",
        "coefficients",
        "difficulty"
    ]

    for field in required:
        if field not in question:
            return False, f"Missing field: {field}"

    if len(question["equations"]) != 2:
        return False, "Exactly two equations required"

    if len(question["variables"]) != 2:
        return False, "Exactly two variables required"

    solution = question["solution"]

    if len(solution) != 2:
        return False, "Exactly two solution values required"

    for value in solution.values():
        if not isinstance(value, int):
            return False, "Solution must be integer"

        if not 1 <= value <= 20:
            return False, "Solution must be between 1 and 20"

    a1, b1, _ = question["coefficients"][0]
    a2, b2, _ = question["coefficients"][1]

    determinant = a1*b2 - a2*b1

    if determinant == 0:
        return False, "System has no unique solution"

    if not verify_solution(
        question["coefficients"],
        question["variables"],
        solution
    ):
        return False, "SymPy verification failed"

    return True, "VALID"
''',

"uniqueness.py": r'''
import hashlib
import json


def canonical_signature(question):
    data = {
        "equations": question["equations"],
        "variables": question["variables"],
        "coefficients": question["coefficients"]
    }

    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":")
    )


def fingerprint(question):
    return hashlib.sha256(
        canonical_signature(question).encode()
    ).hexdigest()


def is_unique(question, fingerprints):
    fp = fingerprint(question)

    if fp in fingerprints:
        return False, fp

    fingerprints.add(fp)

    return True, fp
''',

"difficulty_validator.py": r'''
def calculate_difficulty(question):
    coefficients = question["coefficients"]

    values = []

    for a, b, _ in coefficients:
        values.extend([abs(a), abs(b)])

    maximum = max(values)
    diversity = len(set(values))

    if maximum <= 3 and diversity <= 3:
        return "easy"

    if maximum <= 8:
        return "medium"

    return "hard"


def validate_difficulty(question):
    declared = question["difficulty"]
    calculated = calculate_difficulty(question)

    order = {
        "easy": 0,
        "medium": 1,
        "hard": 2
    }

    distance = abs(
        order[declared] - order[calculated]
    )

    return distance <= 1, calculated
''',

"pipeline.py": r'''
from equation_generator import generate_question
from equation_validator import validate_question
from difficulty_validator import validate_difficulty
from uniqueness import fingerprint


def generate_options(question):
    variables = question["variables"]
    solution = question["solution"]

    v1, v2 = variables

    correct = (
        solution[v1],
        solution[v2]
    )

    candidates = {correct}

    offsets = [
        (-1, 0), (1, 0),
        (0, -1), (0, 1),
        (-1, 1), (1, -1),
        (2, 0), (0, 2)
    ]

    for dx, dy in offsets:
        pair = (
            solution[v1] + dx,
            solution[v2] + dy
        )

        if 1 <= pair[0] <= 20 and 1 <= pair[1] <= 20:
            candidates.add(pair)

        if len(candidates) >= 4:
            break

    # Deterministic fallback
    for x in range(1, 21):
        for y in range(1, 21):
            candidates.add((x, y))

            if len(candidates) >= 4:
                break

        if len(candidates) >= 4:
            break

    candidates = sorted(candidates)[:4]

    if correct not in candidates:
        candidates[-1] = correct

    labels = ["A", "B", "C", "D"]

    return {
        label: {
            v1: pair[0],
            v2: pair[1]
        }
        for label, pair in zip(labels, candidates)
    }


def find_correct_option(question):
    solution = question["solution"]

    for label, option in question["options"].items():
        if option == solution:
            return label

    raise ValueError("Correct option missing")


def build_explanation(question):
    v1, v2 = question["variables"]

    return (
        f"Solving the system gives "
        f"{v1} = {question['solution'][v1]} and "
        f"{v2} = {question['solution'][v2]}."
    )


def build_question(difficulty, seed):
    question = generate_question(
        difficulty=difficulty,
        seed=seed
    )

    valid, reason = validate_question(question)

    if not valid:
        return None, reason

    difficulty_ok, calculated = validate_difficulty(question)

    if not difficulty_ok:
        return None, (
            f"Difficulty mismatch: "
            f"declared={difficulty}, "
            f"calculated={calculated}"
        )

    question["options"] = generate_options(question)

    question["correct_answer"] = find_correct_option(
        question
    )

    question["question_text"] = (
        "Solve the following system of equations. "
        "Determine the value of each variable."
    )

    question["explanation"] = build_explanation(
        question
    )

    question["fingerprint"] = fingerprint(
        question
    )

    question["validation_status"] = "verified"
    question["source_type"] = "original"

    return question, "VALID"
''',

"bank_generator.py": r'''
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
''',

"bank_analyzer.py": r'''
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
''',

"README.md": r'''
# Mathematical Equation Question Factory

Deterministic generator for original dMAT-style mathematical equation questions.

Pipeline:

Generation
→ SymPy verification
→ Correctness validation
→ Difficulty validation
→ Option generation
→ Uniqueness
→ JSONL storage

Source constraints used:

- systems of equations
- unique solution
- integer solution values
- values from 1–20

This project does not copy official questions or diagrams.
'''
}


for filename, content in files.items():
    path = BASE / filename
    path.write_text(
        content.lstrip(),
        encoding="utf-8"
    )
    print(f"[CREATED] {path}")


data_dir = BASE / "data"
data_dir.mkdir(
    parents=True,
    exist_ok=True
)

print()
print("All Mathematical Equation Factory files created.")
