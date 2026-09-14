from __future__ import annotations

from latin_generator import (
    generate_candidate,
    get_symbols,
)

from latin_solver import (
    count_solutions,
    unique_solution,
)

from latin_validator import (
    validate_question,
)

from option_generator import (
    generate_options,
)

from uniqueness import (
    exact_fingerprint,
    structural_fingerprint,
    answer_fingerprint,
)

from difficulty_validator import (
    is_valid_configuration,
)


def build_question(
    size: int,
    missing_count: int,
    difficulty: str,
    rng,
    seed: int,
    removal_mode: str = "random"
) -> dict:

    if not is_valid_configuration(
        difficulty,
        size,
        missing_count
    ):
        raise ValueError(
            "Invalid size/missing-count/difficulty "
            "combination."
        )

    candidate = generate_candidate(
        size=size,
        missing_count=missing_count,
        rng=rng,
        mode=removal_mode
    )

    grid = candidate["grid"]

    # Validate the generated complete square.
    from latin_validator import (
        validate_complete_square,
        validate_puzzle,
    )

    if not validate_complete_square(
        candidate["solution_grid"]
    ):
        raise ValueError(
            "Generated solution is not a Latin Square."
        )

    if not validate_puzzle(grid):
        raise ValueError(
            "Generated puzzle is invalid."
        )

    # The crucial uniqueness test.
    solution_count = count_solutions(
        grid,
        limit=2
    )

    if solution_count != 1:
        raise ValueError(
            f"Puzzle has {solution_count} solutions."
        )

    solved = unique_solution(grid)

    if solved is None:
        raise ValueError(
            "Could not obtain unique solution."
        )

    positions = candidate[
        "missing_positions"
    ]

    correct_answers = [
        solved[r][c]
        for r, c in positions
    ]

    symbols = get_symbols(
        size
    )

    option_result = generate_options(
        correct_answers=correct_answers,
        symbols=sorted(symbols),
        seed=seed
    )

    question = {
        "category": "latin_square",
        "difficulty": difficulty,
        "size": size,
        "question_text": (
            "Complete the Latin Square by selecting "
            "the correct value for the missing cell(s)."
        ),
        "grid": grid,
        "solution_grid": candidate[
            "solution_grid"
        ],
        "missing_positions": positions,
        "correct_answers": correct_answers,
        "options": option_result["options"],
        "correct_options": option_result[
            "correct_option"
        ],
        "solution_count": solution_count,
        "validation_status": "verified",
        "source_type": "original",
    }

    question["fingerprint"] = (
        exact_fingerprint(question)
    )

    question["structural_fingerprint"] = (
        structural_fingerprint(question)
    )

    question["answer_fingerprint"] = (
        answer_fingerprint(question)
    )

    if not validate_question(question):
        raise ValueError(
            "Final question validation failed."
        )

    return question
