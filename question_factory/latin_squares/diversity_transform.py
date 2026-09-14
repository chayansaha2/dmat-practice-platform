from __future__ import annotations

import random
from copy import deepcopy


def transform_square(
    grid: list[list[str]],
    solution: list[list[str]],
    missing_positions: list[list[int]] | list[tuple[int, int]],
    rng: random.Random,
):
    """
    Apply independent row and column permutations.

    This preserves the Latin-square property and preserves
    the number of valid completions of the puzzle.

    The same transformation is applied to:
      - puzzle grid
      - complete solution
      - missing-cell positions
    """

    size = len(solution)

    row_order = list(range(size))
    col_order = list(range(size))

    rng.shuffle(row_order)
    rng.shuffle(col_order)

    new_solution = [
        [
            solution[r][c]
            for c in col_order
        ]
        for r in row_order
    ]

    new_grid = [
        [
            grid[r][c]
            for c in col_order
        ]
        for r in row_order
    ]

    old_missing = {
        (int(r), int(c))
        for r, c in missing_positions
    }

    row_map = {
        old: new
        for new, old in enumerate(row_order)
    }

    col_map = {
        old: new
        for new, old in enumerate(col_order)
    }

    new_missing = sorted(
        (
            row_map[r],
            col_map[c],
        )
        for r, c in old_missing
    )

    return (
        new_grid,
        new_solution,
        new_missing,
    )


def transform_question(
    question: dict,
    rng: random.Random,
) -> dict:

    question = deepcopy(question)

    (
        new_grid,
        new_solution,
        new_missing,
    ) = transform_square(
        grid=question["grid"],
        solution=question["solution_grid"],
        missing_positions=question[
            "missing_positions"
        ],
        rng=rng,
    )

    question["grid"] = new_grid
    question["solution_grid"] = new_solution
    question["missing_positions"] = new_missing

    question["correct_answers"] = [
        new_solution[r][c]
        for r, c in new_missing
    ]

    return question
