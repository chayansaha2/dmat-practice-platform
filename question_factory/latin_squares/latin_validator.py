from __future__ import annotations


SUPPORTED_SIZES = {4, 5, 6, 7}


def validate_complete_square(
    square: list[list[str]]
) -> bool:

    size = len(square)

    if size not in SUPPORTED_SIZES:
        return False

    if any(
        len(row) != size
        for row in square
    ):
        return False

    symbols = set(square[0])

    if len(symbols) != size:
        return False

    for row in square:

        if len(set(row)) != size:
            return False

        if set(row) != symbols:
            return False

    for col in range(size):

        column = [
            square[row][col]
            for row in range(size)
        ]

        if len(set(column)) != size:
            return False

        if set(column) != symbols:
            return False

    return True


def validate_puzzle(
    grid: list[list[str]]
) -> bool:

    size = len(grid)

    if size not in SUPPORTED_SIZES:
        return False

    if any(
        len(row) != size
        for row in grid
    ):
        return False

    missing = sum(
        value == "?"
        for row in grid
        for value in row
    )

    if missing < 1:
        return False

    visible = {
        value
        for row in grid
        for value in row
        if value != "?"
    }

    if len(visible) != size:
        return False

    # No row may contain duplicate visible symbols.
    for row in grid:

        values = [
            value
            for value in row
            if value != "?"
        ]

        if len(values) != len(set(values)):
            return False

    # No column may contain duplicate visible symbols.
    for col in range(size):

        values = [
            grid[row][col]
            for row in range(size)
            if grid[row][col] != "?"
        ]

        if len(values) != len(set(values)):
            return False

    return True


def validate_question(
    question: dict
) -> bool:

    required = {
        "size",
        "grid",
        "solution_grid",
        "missing_positions",
        "correct_answers",
        "options",
        "correct_options",
        "difficulty",
    }

    if not required.issubset(question):
        return False

    size = question["size"]

    if not validate_complete_square(
        question["solution_grid"]
    ):
        return False

    if not validate_puzzle(
        question["grid"]
    ):
        return False

    if len(question["missing_positions"]) != len(
        question["correct_answers"]
    ):
        return False

    for r, c in question["missing_positions"]:

        if not (
            0 <= r < size
            and 0 <= c < size
        ):
            return False

        if question["grid"][r][c] != "?":
            return False

    return True
