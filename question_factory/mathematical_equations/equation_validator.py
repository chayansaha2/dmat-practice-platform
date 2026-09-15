from __future__ import annotations

from .equation_solver import verify_solution


def validate_question(question):
    required = {
        "equations",
        "variables",
        "solution",
        "coefficients",
    }

    missing = required - set(question)

    if missing:
        return False, f"Missing fields: {sorted(missing)}"

    variables = question["variables"]
    equations = question["equations"]
    coefficients = question["coefficients"]
    solution = question["solution"]

    variable_count = len(variables)

    if variable_count not in {2, 3, 4}:
        return False, "Variable count must be 2, 3, or 4"

    if len(equations) != variable_count:
        return False, "Equation count must equal variable count"

    if len(coefficients) != variable_count:
        return False, "Coefficient row count must equal variable count"

    if len(solution) != variable_count:
        return False, "Solution variable count mismatch"

    if set(solution.keys()) != set(variables):
        return False, "Solution variables do not match variable list"

    for value in solution.values():
        if not isinstance(value, int):
            return False, "Solutions must be integers"

        if not 1 <= value <= 20:
            return False, "Solutions must be between 1 and 20"

    for row in coefficients:
        if len(row) != variable_count + 1:
            return False, "Invalid coefficient row length"

    if not verify_solution(
        coefficients,
        variables,
        solution,
    ):
        return False, "SymPy verification failed"

    return True, "VALID"
