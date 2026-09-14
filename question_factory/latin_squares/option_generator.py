from __future__ import annotations

import random


def generate_options(
    correct_answers: list[str],
    symbols: list[str],
    seed: int
) -> dict:

    """
    Generate four answer choices from the complete answer signature.

    For multi-blank questions, the answer signature preserves
    the displayed missing-cell order.

    The four choices are shuffled deterministically so that the
    correct answer is not always option A.
    """

    correct = "|".join(correct_answers)

    distractors = []

    for shift in range(1, len(symbols)):

        candidate = [
            symbols[
                (symbols.index(value) + shift)
                % len(symbols)
            ]
            for value in correct_answers
        ]

        signature = "|".join(candidate)

        if (
            signature != correct
            and signature not in distractors
        ):
            distractors.append(signature)

    # Deterministic rotation of distractors.
    rotation = seed % len(distractors)

    distractors = (
        distractors[rotation:]
        + distractors[:rotation]
    )

    values = [
        correct
    ] + distractors[:3]

    # IMPORTANT:
    # Shuffle the complete answer choices so the correct
    # answer is distributed across A/B/C/D.
    rng = random.Random(seed)

    rng.shuffle(values)

    option_labels = [
        "A",
        "B",
        "C",
        "D",
    ]

    option_values = dict(
        zip(
            option_labels,
            values
        )
    )

    correct_label = next(
        label
        for label, value in option_values.items()
        if value == correct
    )

    return {
        "options": option_values,
        "correct_option": correct_label,
    }


def parse_option(
    value: str
) -> list[str]:

    return value.split("|")
