from __future__ import annotations


def get_symbols(grid: list[list[str]]) -> set[str]:

    size = len(grid)

    symbols = set()

    for row in grid:
        for value in row:
            if value != "?":
                symbols.add(value)

    if len(symbols) != size:
        raise ValueError(
            f"Could not infer {size} symbols. "
            f"Found {len(symbols)}."
        )

    return symbols


def candidates(
    grid: list[list[str]],
    row: int,
    col: int,
    symbols: set[str]
) -> set[str]:

    if grid[row][col] != "?":
        return {grid[row][col]}

    row_used = {
        value
        for value in grid[row]
        if value != "?"
    }

    col_used = {
        grid[r][col]
        for r in range(len(grid))
        if grid[r][col] != "?"
    }

    return symbols - row_used - col_used


def propagate(
    grid: list[list[str]],
    symbols: set[str]
) -> bool:

    changed = True

    while changed:

        changed = False

        for r in range(len(grid)):
            for c in range(len(grid)):

                if grid[r][c] != "?":
                    continue

                possible = candidates(
                    grid,
                    r,
                    c,
                    symbols
                )

                if not possible:
                    return False

                if len(possible) == 1:
                    grid[r][c] = next(iter(possible))
                    changed = True

    return True


def find_best_empty_cell(
    grid: list[list[str]],
    symbols: set[str]
):

    best = None

    for r in range(len(grid)):
        for c in range(len(grid)):

            if grid[r][c] != "?":
                continue

            possible = candidates(
                grid,
                r,
                c,
                symbols
            )

            if not possible:
                return r, c, set()

            if (
                best is None
                or len(possible) < len(best[2])
            ):
                best = (
                    r,
                    c,
                    possible
                )

    return best


def solve_all(
    grid: list[list[str]],
    max_solutions: int = 2
) -> list[list[list[str]]]:

    symbols = get_symbols(grid)

    working = [
        row[:]
        for row in grid
    ]

    solutions = []

    def backtrack():

        if len(solutions) >= max_solutions:
            return

        local = [
            row[:]
            for row in working
        ]

        if not propagate(local, symbols):
            return

        cell = find_best_empty_cell(
            local,
            symbols
        )

        if cell is None:
            solutions.append(local)
            return

        row, col, possible = cell

        if not possible:
            return

        for value in sorted(possible):

            branch = [
                r[:]
                for r in local
            ]

            branch[row][col] = value

            old_working = working[:]

            working.clear()
            working.extend(branch)

            backtrack()

            working.clear()
            working.extend(old_working)

            if len(solutions) >= max_solutions:
                return

    backtrack()

    return solutions


def count_solutions(
    grid: list[list[str]],
    limit: int = 2
) -> int:

    return len(
        solve_all(
            grid,
            max_solutions=limit
        )
    )


def unique_solution(
    grid: list[list[str]]
):

    solutions = solve_all(
        grid,
        max_solutions=2
    )

    if len(solutions) == 1:
        return solutions[0]

    return None
