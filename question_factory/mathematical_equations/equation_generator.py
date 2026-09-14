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
