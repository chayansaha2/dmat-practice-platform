from __future__ import annotations

import random
from typing import List, Dict


VARIABLE_SETS = {
    2: [
        ["A", "B"],
        ["X", "Y"],
        ["P", "Q"],
        ["M", "N"],
        ["C", "D"],
    ],
    3: [
        ["A", "B", "C"],
        ["X", "Y", "Z"],
        ["P", "Q", "R"],
        ["M", "N", "O"],
    ],
    4: [
        ["A", "B", "C", "D"],
        ["W", "X", "Y", "Z"],
        ["P", "Q", "R", "S"],
    ],
}


def format_equation(coefficients: List[int], variables: List[str], result: int) -> str:
    terms = []

    for coefficient, variable in zip(coefficients, variables):
        if coefficient == 0:
            continue

        magnitude = abs(coefficient)

        if magnitude == 1:
            term = variable
        else:
            term = f"{magnitude}{variable}"

        if not terms:
            if coefficient < 0:
                term = f"-{term}"
        else:
            sign = "+" if coefficient > 0 else "-"
            term = f" {sign} {term}"

        terms.append(term)

    if not terms:
        raise ValueError("Equation cannot have all-zero coefficients.")

    return f"{''.join(terms)} = {result}"


def _variable_count(difficulty: str, rng: random.Random) -> int:
    if difficulty == "easy":
        return 2

    if difficulty == "medium":
        return rng.choice([2, 3])

    return rng.choice([3, 4])


def _coefficient_range(difficulty: str):
    if difficulty == "easy":
        return 1, 4

    if difficulty == "medium":
        return -6, 6

    return -9, 9


def _generate_independent_matrix(
    variable_count: int,
    difficulty: str,
    rng: random.Random,
):
    from sympy import Matrix

    low, high = _coefficient_range(difficulty)

    for _ in range(500):
        matrix = []

        for _row in range(variable_count):
            row = [
                rng.randint(low, high)
                for _ in range(variable_count)
            ]

            while all(value == 0 for value in row):
                row = [
                    rng.randint(low, high)
                    for _ in range(variable_count)
                ]

            matrix.append(row)

        candidate = Matrix(matrix)

        if candidate.rank() == variable_count:
            return matrix

    raise RuntimeError("Unable to generate an independent coefficient matrix.")


def generate_question(difficulty="easy", seed=None):
    if difficulty not in {"easy", "medium", "hard"}:
        raise ValueError("Invalid difficulty")

    rng = random.Random(seed)

    variable_count = _variable_count(difficulty, rng)
    variables = rng.choice(VARIABLE_SETS[variable_count])

    solution_values = {
        variable: rng.randint(1, 20)
        for variable in variables
    }

    matrix = _generate_independent_matrix(
        variable_count,
        difficulty,
        rng,
    )

    equations = []
    coefficients = []

    values = [
        solution_values[variable]
        for variable in variables
    ]

    for row in matrix:
        result = sum(
            coefficient * value
            for coefficient, value in zip(row, values)
        )

        equations.append(
            format_equation(
                row,
                variables,
                result,
            )
        )

        coefficients.append(
            [*row, result]
        )

    return {
        "equations": equations,
        "variables": variables,
        "solution": solution_values,
        "coefficients": coefficients,
        "difficulty": difficulty,
    }
