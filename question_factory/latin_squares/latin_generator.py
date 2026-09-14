from __future__ import annotations

import random


SYMBOL_POOL = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


SUPPORTED_SIZES = (4, 5, 6, 7)


def get_symbols(size: int) -> list[str]:
    if size not in SUPPORTED_SIZES:
        raise ValueError(
            f"Unsupported size {size}. "
            f"Supported sizes: {SUPPORTED_SIZES}"
        )

    return SYMBOL_POOL[:size]


def generate_latin_square(
    size: int,
    rng: random.Random
) -> list[list[str]]:

    symbols = get_symbols(size)

    # Base cyclic Latin Square.
    base = [
        [
            (row + col) % size
            for col in range(size)
        ]
        for row in range(size)
    ]

    # Independent row permutation.
    rows = list(range(size))
    rng.shuffle(rows)

    # Independent column permutation.
    cols = list(range(size))
    rng.shuffle(cols)

    # Independent symbol permutation.
    shuffled_symbols = symbols[:]
    rng.shuffle(shuffled_symbols)

    square = [
        [
            shuffled_symbols[
                base[rows[r]][cols[c]]
            ]
            for c in range(size)
        ]
        for r in range(size)
    ]

    return square


def remove_cells(
    square: list[list[str]],
    missing_count: int,
    rng: random.Random,
    mode: str = "random"
) -> tuple[list[list[str]], list[tuple[int, int]]]:

    size = len(square)

    if not 1 <= missing_count < size * size:
        raise ValueError("Invalid missing-cell count.")

    positions = [
        (r, c)
        for r in range(size)
        for c in range(size)
    ]

    if mode == "random":
        rng.shuffle(positions)

    elif mode == "spread":
        # Prefer cells distributed across rows and columns.
        positions.sort(
            key=lambda p: (
                (p[0] * 37 + p[1] * 61 + rng.random())
            )
        )

    elif mode == "cluster":
        center = size // 2

        positions.sort(
            key=lambda p: (
                abs(p[0] - center)
                + abs(p[1] - center)
                + rng.random() * 0.25
            )
        )

    else:
        raise ValueError(f"Unknown removal mode: {mode}")

    selected = positions[:missing_count]

    puzzle = [
        row[:]
        for row in square
    ]

    for r, c in selected:
        puzzle[r][c] = "?"

    return puzzle, selected


def generate_candidate(
    size: int,
    missing_count: int,
    rng: random.Random,
    mode: str = "random"
) -> dict:

    solution = generate_latin_square(
        size,
        rng
    )

    puzzle, missing_positions = remove_cells(
        solution,
        missing_count,
        rng,
        mode
    )

    return {
        "size": size,
        "grid": puzzle,
        "solution_grid": solution,
        "missing_positions": missing_positions,
    }
