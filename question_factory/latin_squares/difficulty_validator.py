from __future__ import annotations


def allowed_configurations(
    difficulty: str
) -> dict:

    if difficulty == "easy":

        return {
            4: (1, 2),
            5: (1, 2),
        }

    if difficulty == "medium":

        return {
            5: (2, 3),
            6: (2, 4),
        }

    if difficulty == "hard":

        return {
            6: (3, 5),
            7: (2, 6),
        }

    raise ValueError(
        f"Unknown difficulty: {difficulty}"
    )


def is_valid_configuration(
    difficulty: str,
    size: int,
    missing_count: int
) -> bool:

    configs = allowed_configurations(
        difficulty
    )

    if size not in configs:
        return False

    minimum, maximum = configs[size]

    return (
        minimum
        <= missing_count
        <= maximum
    )


def classify(
    size: int,
    missing_count: int
) -> str:

    # Difficulty based on grid size and
    # number of missing cells.

    if size == 4 and missing_count <= 2:
        return "easy"

    if size == 5 and missing_count <= 2:
        return "easy"

    if (
        size == 5
        and 2 <= missing_count <= 3
    ):
        return "medium"

    if (
        size == 6
        and 2 <= missing_count <= 4
    ):
        return "medium"

    if (
        size == 6
        and missing_count >= 3
    ):
        return "hard"

    if size == 7:
        return "hard"

    return "medium"


def validate(
    question: dict
) -> bool:

    return is_valid_configuration(
        question["difficulty"],
        question["size"],
        len(question["missing_positions"])
    )
