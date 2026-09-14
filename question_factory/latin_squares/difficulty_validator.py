from __future__ import annotations

from collections import Counter


SUPPORTED = {
    "easy",
    "medium",
    "hard",
}


def allowed_configurations(difficulty: str) -> list[tuple[int, int]]:
    """
    (grid_size, missing_cell_count)

    Hard intentionally requires more missing cells.
    This prevents a large grid with only one or two obvious
    blanks from being classified as genuinely hard.
    """

    if difficulty == "easy":
        return [
            (4, 1),
            (4, 2),
            (5, 1),
            (5, 2),
        ]

    if difficulty == "medium":
        return [
            (5, 2),
            (5, 3),
            (6, 2),
            (6, 3),
        ]

    if difficulty == "hard":
        return [
            (6, 4),
            (6, 5),
            (7, 3),
            (7, 4),
            (7, 5),
            (7, 6),
        ]

    raise ValueError(
        f"Unknown difficulty: {difficulty}"
    )


def is_valid_configuration(
    difficulty: str,
    size: int,
    missing_count: int,
) -> bool:

    return (
        size,
        missing_count
    ) in allowed_configurations(difficulty)


def candidate_sizes(grid: list[list[str]]) -> list[int]:
    """
    Calculate the number of legal candidates for every blank.
    """

    size = len(grid)

    symbols = {
        value
        for row in grid
        for value in row
        if value != "?"
    }

    result = []

    for r in range(size):
        for c in range(size):

            if grid[r][c] != "?":
                continue

            row_used = {
                value
                for value in grid[r]
                if value != "?"
            }

            col_used = {
                grid[x][c]
                for x in range(size)
                if grid[x][c] != "?"
            }

            possible = (
                symbols
                - row_used
                - col_used
            )

            result.append(len(possible))

    return result


def complexity_metrics(
    grid: list[list[str]]
) -> dict:

    size = len(grid)

    missing = sum(
        value == "?"
        for row in grid
        for value in row
    )

    candidate_counts = candidate_sizes(grid)

    if not candidate_counts:
        return {
            "size": size,
            "missing": missing,
            "ambiguous": 0,
            "max_candidates": 0,
            "candidate_sum": 0,
            "score": 0.0,
        }

    ambiguous = sum(
        count > 1
        for count in candidate_counts
    )

    max_candidates = max(
        candidate_counts
    )

    candidate_sum = sum(
        candidate_counts
    )

    # Complexity score.
    #
    # Larger grids contribute more.
    # More blanks contribute more.
    # Multiple candidates indicate genuine
    # constraint ambiguity.

    score = (
        size * 1.5
        + missing * 2.5
        + ambiguous * 3.5
        + max_candidates * 2.0
        + candidate_sum * 0.75
    )

    return {
        "size": size,
        "missing": missing,
        "ambiguous": ambiguous,
        "max_candidates": max_candidates,
        "candidate_sum": candidate_sum,
        "score": round(score, 2),
    }


def minimum_complexity(difficulty: str) -> float:

    if difficulty == "easy":
        return 0.0

    if difficulty == "medium":
        return 17.0

    if difficulty == "hard":
        return 32.0

    raise ValueError(
        f"Unknown difficulty: {difficulty}"
    )


def validate_complexity(
    grid: list[list[str]],
    difficulty: str,
) -> bool:

    metrics = complexity_metrics(grid)

    return (
        metrics["score"]
        >= minimum_complexity(difficulty)
    )


def validate(question: dict) -> bool:

    difficulty = question["difficulty"]

    if difficulty not in SUPPORTED:
        return False

    if not is_valid_configuration(
        difficulty,
        question["size"],
        len(question["missing_positions"]),
    ):
        return False

    return validate_complexity(
        question["grid"],
        difficulty,
    )


def difficulty_report(
    questions: list[dict]
) -> dict:

    report = {
        difficulty: {
            "count": 0,
            "average_score": 0.0,
            "minimum_score": None,
            "maximum_score": None,
            "ambiguous_total": 0,
        }
        for difficulty in [
            "easy",
            "medium",
            "hard",
        ]
    }

    scores = {
        difficulty: []
        for difficulty in [
            "easy",
            "medium",
            "hard",
        ]
    }

    for question in questions:

        difficulty = question["difficulty"]

        metrics = complexity_metrics(
            question["grid"]
        )

        scores[difficulty].append(
            metrics["score"]
        )

        report[difficulty][
            "count"
        ] += 1

        report[difficulty][
            "ambiguous_total"
        ] += metrics["ambiguous"]

    for difficulty in scores:

        values = scores[difficulty]

        if not values:
            continue

        report[difficulty][
            "average_score"
        ] = round(
            sum(values) / len(values),
            2
        )

        report[difficulty][
            "minimum_score"
        ] = min(values)

        report[difficulty][
            "maximum_score"
        ] = max(values)

    return report
