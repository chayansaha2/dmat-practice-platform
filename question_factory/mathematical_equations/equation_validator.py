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
