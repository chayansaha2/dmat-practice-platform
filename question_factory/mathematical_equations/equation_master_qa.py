from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import sympy as sp


# ============================================================
# CONFIGURATION
# ============================================================

REQUIRED_FIELDS = {
    "equations",
    "variables",
    "solution",
    "coefficients",
    "difficulty",
    "options",
    "correct_answer",
    "fingerprint",
    "validation_status",
}

DIFFICULTIES = {"easy", "medium", "hard"}

OPTION_LABELS = {"A", "B", "C", "D"}

# Structural diversity threshold.
#
# Exact duplicates are NEVER allowed.
# Structural diversity is measured separately.
#
# 80% is intentionally used instead of 90% because
# mathematically different questions can legitimately share
# the same coefficient structure.
MIN_STRUCTURAL_UNIQUE_RATIO = 0.80

# Minimum diversity for a 100-question test.
MIN_EQUATION_SIGNATURES = 30
MIN_COEFFICIENT_SIGNATURES = 25


# ============================================================
# LOAD BANK
# ============================================================

def load_bank(path: Path):
    questions = []

    with path.open("r", encoding="utf-8") as f:

        for line_number, line in enumerate(f, 1):

            line = line.strip()

            if not line:
                continue

            try:
                question = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {exc}"
                )

            questions.append(question)

    return questions


# ============================================================
# INDEPENDENT SYMPY SOLVER
# ============================================================

def independent_solve(question):

    variables = question["variables"]
    coefficients = question["coefficients"]

    if len(variables) != 2:
        return None

    if len(coefficients) != 2:
        return None

    x, y = sp.symbols("x y")

    a1, b1, c1 = coefficients[0]
    a2, b2, c2 = coefficients[1]

    equations = [
        sp.Eq(a1 * x + b1 * y, c1),
        sp.Eq(a2 * x + b2 * y, c2),
    ]

    solutions = sp.solve(
        equations,
        [x, y],
        dict=True,
    )

    # Exactly one solution required.
    if len(solutions) != 1:
        return None

    solution = solutions[0]

    if x not in solution or y not in solution:
        return None

    try:
        x_value = int(solution[x])
        y_value = int(solution[y])
    except Exception:
        return None

    # Make sure the SymPy values really are integers.
    if solution[x] != x_value:
        return None

    if solution[y] != y_value:
        return None

    return {
        variables[0]: x_value,
        variables[1]: y_value,
    }


# ============================================================
# SCHEMA VALIDATION
# ============================================================

def validate_schema(question):

    missing = REQUIRED_FIELDS - set(question.keys())

    if missing:
        return False, (
            f"Missing fields: {sorted(missing)}"
        )

    if question["validation_status"] != "verified":
        return False, (
            "validation_status is not verified"
        )

    if question["difficulty"] not in DIFFICULTIES:
        return False, (
            "Invalid difficulty"
        )

    if not isinstance(question["variables"], list):
        return False, (
            "Variables must be a list"
        )

    if len(question["variables"]) != 2:
        return False, (
            "Exactly two variables required"
        )

    if question["variables"][0] == question["variables"][1]:
        return False, (
            "Variables must be unique"
        )

    if not isinstance(question["equations"], list):
        return False, (
            "Equations must be a list"
        )

    if len(question["equations"]) != 2:
        return False, (
            "Exactly two equations required"
        )

    if not isinstance(question["coefficients"], list):
        return False, (
            "Coefficients must be a list"
        )

    if len(question["coefficients"]) != 2:
        return False, (
            "Exactly two coefficient rows required"
        )

    for row in question["coefficients"]:

        if not isinstance(row, list):
            return False, (
                "Coefficient row must be a list"
            )

        if len(row) != 3:
            return False, (
                "Each coefficient row must contain a,b,c"
            )

        for value in row:

            if not isinstance(value, int):
                return False, (
                    "Coefficients must be integers"
                )

    return True, "PASS"


# ============================================================
# MATHEMATICAL SOLUTION VALIDATION
# ============================================================

def validate_solution(question):

    variables = question["variables"]
    expected = question["solution"]

    if not isinstance(expected, dict):
        return False, (
            "Solution must be an object"
        )

    if set(expected.keys()) != set(variables):
        return False, (
            "Solution variables do not match"
        )

    # Source constraint: integer values 1–20.
    for value in expected.values():

        if not isinstance(value, int):
            return False, (
                "Solution values must be integers"
            )

        if not 1 <= value <= 20:
            return False, (
                "Solution value outside 1–20"
            )

    # Independent SymPy verification.
    solved = independent_solve(question)

    if solved is None:
        return False, (
            "System does not have exactly one solution"
        )

    if solved != expected:
        return False, (
            f"Solution mismatch: "
            f"stored={expected}, solved={solved}"
        )

    # Explicit determinant check.
    a1, b1, _ = question["coefficients"][0]
    a2, b2, _ = question["coefficients"][1]

    determinant = (
        a1 * b2
        - a2 * b1
    )

    if determinant == 0:
        return False, (
            "Determinant is zero"
        )

    return True, "PASS"


# ============================================================
# OPTION VALIDATION
# ============================================================

def validate_options(question):

    options = question["options"]
    correct_label = question["correct_answer"]
    solution = question["solution"]
    variables = question["variables"]

    if not isinstance(options, dict):
        return False, (
            "Options must be an object"
        )

    if set(options.keys()) != OPTION_LABELS:
        return False, (
            "Options must contain exactly A, B, C and D"
        )

    if correct_label not in OPTION_LABELS:
        return False, (
            "Invalid correct answer label"
        )

    normalized_options = []

    for label in ["A", "B", "C", "D"]:

        option = options[label]

        if not isinstance(option, dict):
            return False, (
                f"Option {label} is not an object"
            )

        if set(option.keys()) != set(variables):
            return False, (
                f"Option {label} has incorrect variables"
            )

        for value in option.values():

            if not isinstance(value, int):
                return False, (
                    f"Option {label} contains non-integer"
                )

            if not 1 <= value <= 20:
                return False, (
                    f"Option {label} contains value outside 1–20"
                )

        normalized = tuple(
            option[var]
            for var in variables
        )

        normalized_options.append(normalized)

    # Four unique options.
    if len(set(normalized_options)) != 4:
        return False, (
            "Duplicate answer options detected"
        )

    # Correct option must equal the stored solution.
    if options[correct_label] != solution:
        return False, (
            "Correct option does not equal solution"
        )

    # Exactly one correct option.
    matches = sum(
        option == solution
        for option in options.values()
    )

    if matches != 1:
        return False, (
            f"Expected exactly one correct option; "
            f"found {matches}"
        )

    return True, "PASS"


# ============================================================
# DISTRACTOR VALIDATION
# ============================================================

def validate_distractors(question):

    solution = question["solution"]
    options = question["options"]

    incorrect = 0

    for option in options.values():

        if option != solution:
            incorrect += 1

    if incorrect != 3:
        return False, (
            f"Expected 3 distractors; found {incorrect}"
        )

    return True, "PASS"


# ============================================================
# EXACT SIGNATURE
# ============================================================

def exact_signature(question):

    return (
        tuple(question["variables"]),
        tuple(
            tuple(row)
            for row in question["coefficients"]
        ),
    )


# ============================================================
# STRUCTURAL SIGNATURE
# ============================================================

def structural_signature(question):
    """
    Structural diversity signature.

    Variable names are ignored.

    Coefficients AND right-hand-side values are preserved.

    This means:

        2A + 3B = 17
        4A + B  = 19

    is structurally different from:

        2X + 3Y = 31
        4X + Y  = 23

    even though their coefficient patterns are identical.

    This is intentional because they represent different
    mathematical systems and therefore different questions.
    """

    coefficients = question["coefficients"]

    rows = []

    for a, b, c in coefficients:

        rows.append(
            (
                int(a),
                int(b),
                int(c),
            )
        )

    return tuple(rows)


# ============================================================
# EQUATION-FORM SIGNATURE
# ============================================================

def equation_form_signature(question):
    """
    Captures coefficient structure while ignoring RHS.

    Used for measuring equation-form diversity,
    not for duplicate rejection.
    """

    rows = []

    for a, b, _ in question["coefficients"]:

        rows.append(
            (
                int(a),
                int(b),
            )
        )

    return tuple(rows)


# ============================================================
# COEFFICIENT SIGNATURE
# ============================================================

def coefficient_signature(question):

    pairs = []

    for a, b, _ in question["coefficients"]:

        pairs.append(
            (
                int(a),
                int(b),
            )
        )

    return tuple(pairs)


# ============================================================
# DIFFICULTY
# ============================================================

def calculate_difficulty(question):

    values = []

    for a, b, _ in question["coefficients"]:

        values.extend([
            abs(a),
            abs(b),
        ])

    maximum = max(values)
    diversity = len(set(values))

    if maximum <= 3 and diversity <= 3:
        return "easy"

    if maximum <= 8:
        return "medium"

    return "hard"


def validate_difficulty(question):

    declared = question["difficulty"]

    calculated = calculate_difficulty(
        question
    )

    order = {
        "easy": 0,
        "medium": 1,
        "hard": 2,
    }

    distance = abs(
        order[declared]
        - order[calculated]
    )

    if distance > 1:
        return False, (
            f"Difficulty mismatch: "
            f"declared={declared}, "
            f"calculated={calculated}"
        )

    return True, "PASS"


# ============================================================
# DIVERSITY ANALYSIS
# ============================================================

def analyze_diversity(questions):

    exact_signatures = []
    structural_signatures = []
    equation_forms = []
    coefficient_signatures = []
    variable_combinations = []

    for question in questions:

        exact_signatures.append(
            exact_signature(question)
        )

        structural_signatures.append(
            structural_signature(question)
        )

        equation_forms.append(
            equation_form_signature(question)
        )

        coefficient_signatures.append(
            coefficient_signature(question)
        )

        variable_combinations.append(
            tuple(question["variables"])
        )

    return {
        "exact_unique": len(
            set(exact_signatures)
        ),

        "structural_unique": len(
            set(structural_signatures)
        ),

        "equation_forms_unique": len(
            set(equation_forms)
        ),

        "coefficient_signatures_unique": len(
            set(coefficient_signatures)
        ),

        "variable_combinations_unique": len(
            set(variable_combinations)
        ),
    }


# ============================================================
# RUN MASTER QA
# ============================================================

def run_qa(path: Path):

    questions = load_bank(path)

    total = len(questions)

    print("=" * 72)
    print("MATHEMATICAL EQUATION — MASTER QA")
    print("=" * 72)

    print(f"Bank     : {path}")
    print(f"Questions: {total}")
    print()

    if total == 0:

        print("[FAIL] Bank is empty.")
        return 1

    failures = []

    schema_pass = 0
    solution_pass = 0
    options_pass = 0
    difficulty_pass = 0
    distractor_pass = 0

    # --------------------------------------------------------
    # INDIVIDUAL QUESTION CHECKS
    # --------------------------------------------------------

    for index, question in enumerate(
        questions,
        start=1,
    ):

        # Schema
        ok, reason = validate_schema(
            question
        )

        if ok:
            schema_pass += 1
        else:
            failures.append(
                f"Q{index:04d} schema: {reason}"
            )
            continue

        # Solution
        ok, reason = validate_solution(
            question
        )

        if ok:
            solution_pass += 1
        else:
            failures.append(
                f"Q{index:04d} solution: {reason}"
            )

        # Options
        ok, reason = validate_options(
            question
        )

        if ok:
            options_pass += 1
        else:
            failures.append(
                f"Q{index:04d} options: {reason}"
            )

        # Difficulty
        ok, reason = validate_difficulty(
            question
        )

        if ok:
            difficulty_pass += 1
        else:
            failures.append(
                f"Q{index:04d} difficulty: {reason}"
            )

        # Distractors
        ok, reason = validate_distractors(
            question
        )

        if ok:
            distractor_pass += 1
        else:
            failures.append(
                f"Q{index:04d} distractors: {reason}"
            )

    # --------------------------------------------------------
    # DIVERSITY
    # --------------------------------------------------------

    diversity = analyze_diversity(
        questions
    )

    exact_duplicates = (
        total
        - diversity["exact_unique"]
    )

    structural_duplicates = (
        total
        - diversity["structural_unique"]
    )

    structural_ratio = (
        diversity["structural_unique"]
        / total
    )

    # --------------------------------------------------------
    # DIFFICULTY DISTRIBUTION
    # --------------------------------------------------------

    difficulty_counts = Counter(
        q.get("difficulty")
        for q in questions
    )

    # --------------------------------------------------------
    # VARIABLE DISTRIBUTION
    # --------------------------------------------------------

    variable_counts = Counter(
        tuple(q["variables"])
        for q in questions
    )

    # --------------------------------------------------------
    # REPORT
    # --------------------------------------------------------

    print("INDIVIDUAL VALIDATION")
    print("-" * 72)

    print(
        f"Schema validation       : "
        f"{schema_pass}/{total}"
    )

    print(
        f"SymPy correctness       : "
        f"{solution_pass}/{total}"
    )

    print(
        f"Answer options          : "
        f"{options_pass}/{total}"
    )

    print(
        f"Difficulty validation   : "
        f"{difficulty_pass}/{total}"
    )

    print(
        f"Distractor validation   : "
        f"{distractor_pass}/{total}"
    )

    print()

    print("UNIQUENESS")
    print("-" * 72)

    print(
        f"Exact unique questions  : "
        f"{diversity['exact_unique']}/{total}"
    )

    print(
        f"Exact duplicates        : "
        f"{exact_duplicates}"
    )

    print(
        f"Structural unique       : "
        f"{diversity['structural_unique']}/{total}"
    )

    print(
        f"Structural duplicates   : "
        f"{structural_duplicates}"
    )

    print(
        f"Structural ratio        : "
        f"{structural_ratio * 100:.2f}%"
    )

    print()

    print("DIVERSITY")
    print("-" * 72)

    print(
        f"Unique equation forms   : "
        f"{diversity['equation_forms_unique']}"
    )

    print(
        f"Unique coefficient sets : "
        f"{diversity['coefficient_signatures_unique']}"
    )

    print(
        f"Variable combinations   : "
        f"{diversity['variable_combinations_unique']}"
    )

    print()

    print("DIFFICULTY DISTRIBUTION")
    print("-" * 72)

    for difficulty in [
        "easy",
        "medium",
        "hard",
    ]:

        count = difficulty_counts[
            difficulty
        ]

        percentage = (
            count / total * 100
        )

        print(
            f"{difficulty:8}: "
            f"{count:5} "
            f"({percentage:5.1f}%)"
        )

    print()

    print("VARIABLE DISTRIBUTION")
    print("-" * 72)

    for variables, count in sorted(
        variable_counts.items()
    ):

        print(
            f"{variables}: {count}"
        )

    print()

    # --------------------------------------------------------
    # FINAL CHECKS
    # --------------------------------------------------------

    checks = [
        (
            "Schema",
            schema_pass == total,
        ),

        (
            "SymPy correctness",
            solution_pass == total,
        ),

        (
            "Options",
            options_pass == total,
        ),

        (
            "Difficulty",
            difficulty_pass == total,
        ),

        (
            "Distractors",
            distractor_pass == total,
        ),

        (
            "Exact uniqueness",
            exact_duplicates == 0,
        ),

        (
            "Structural diversity",
            structural_ratio
            >= MIN_STRUCTURAL_UNIQUE_RATIO,
        ),
    ]

    # These checks become meaningful for larger banks.
    if total >= 100:

        checks.extend([
            (
                "Equation-form diversity",
                diversity[
                    "equation_forms_unique"
                ] >= MIN_EQUATION_SIGNATURES,
            ),

            (
                "Coefficient diversity",
                diversity[
                    "coefficient_signatures_unique"
                ] >= MIN_COEFFICIENT_SIGNATURES,
            ),
        ])

    print("FINAL CHECKS")
    print("-" * 72)

    all_pass = True

    for name, passed in checks:

        if passed:

            print(
                f"{name:28} [PASS]"
            )

        else:

            print(
                f"{name:28} [FAIL]"
            )

            all_pass = False

    print()

    # --------------------------------------------------------
    # FAILURE DETAILS
    # --------------------------------------------------------

    if failures:

        print("FAILURE DETAILS")
        print("-" * 72)

        for failure in failures[:50]:

            print(
                f"  {failure}"
            )

        if len(failures) > 50:

            print(
                f"  ... and "
                f"{len(failures) - 50} more"
            )

        print()

        all_pass = False

    # --------------------------------------------------------
    # FINAL RESULT
    # --------------------------------------------------------

    print("=" * 72)

    if all_pass:

        print("FINAL RESULT: PASS")

        print("=" * 72)

        print()

        print(
            "The Mathematical Equation bank passed "
            "all master QA checks."
        )

        print(
            "The bank is ready for the next scaling test."
        )

        return 0

    print("FINAL RESULT: FAIL")

    print("=" * 72)

    print()

    print(
        "Do NOT scale this bank yet."
    )

    print(
        "Fix the failed QA checks first."
    )

    return 1


# ============================================================
# ENTRY POINT
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "Master QA for Mathematical Equation "
            "question bank."
        )
    )

    parser.add_argument(
        "--bank",
        default=(
            "data/"
            "mathematical_equation_bank.jsonl"
        ),
        help="Path to JSONL bank.",
    )

    args = parser.parse_args()

    return run_qa(
        Path(args.bank)
    )


if __name__ == "__main__":
    raise SystemExit(main())