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
