from __future__ import annotations


def generate_options(
    correct_answers: list[str],
    symbols: list[str],
    seed: int
) -> dict:

    """
    Options are generated from the complete answer signature.

    For multi-blank questions the answer signature is the sequence
    of answers in the displayed missing-cell order.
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

        if signature != correct and signature not in distractors:
            distractors.append(signature)

    # Deterministic rotation.
    rotation = seed % len(distractors)

    distractors = (
        distractors[rotation:]
        + distractors[:rotation]
    )

    values = [
        correct
    ] + distractors[:3]

    option_labels = ["A", "B", "C", "D"]

    option_values = dict(
        zip(option_labels, values)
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
