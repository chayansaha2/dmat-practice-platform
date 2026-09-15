from __future__ import annotations

from sympy import Matrix, symbols


def solve_system(coefficients, variables):
    """
    Solve a linear system represented as rows:

        [a1, a2, ..., an, b]

    where:
        a1*x1 + a2*x2 + ... + an*xn = b

    Returns a unique integer solution or None.
    """

    variable_count = len(variables)

    if len(coefficients) != variable_count:
        return None

    if any(len(row) != variable_count + 1 for row in coefficients):
        return None

    matrix = Matrix(
        [row[:variable_count] for row in coefficients]
    )

    rhs = Matrix(
        [row[variable_count] for row in coefficients]
    )

    if matrix.rank() != variable_count:
        return None

    augmented = matrix.row_join(rhs)

    if augmented.rank() != variable_count:
        return None

    solution_vector = matrix.inv() * rhs

    result = {}

    for index, variable_name in enumerate(variables):
        value = solution_vector[index]

        if not value.is_integer:
            return None

        result[variable_name] = int(value)

    return result


def verify_solution(coefficients, variables, expected):
    solved = solve_system(
        coefficients,
        variables,
    )

    if solved is None:
        return False

    return solved == {
        variable: int(expected[variable])
        for variable in variables
    }
