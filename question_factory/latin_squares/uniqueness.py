from __future__ import annotations

import hashlib
import json


def _hash(payload) -> str:

    raw = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


def exact_fingerprint(
    question: dict
) -> str:

    payload = {
        "size": question["size"],
        "grid": question["grid"],
        "missing_positions": question[
            "missing_positions"
        ],
    }

    return _hash(payload)


def normalize_symbols(
    square: list[list[str]]
) -> list[list[str]]:

    """
    Normalize symbol names according to first appearance.

    Example:

    X Y Z
    Z X Y

    becomes:

    A B C
    C A B
    """

    mapping = {}
    next_symbol = 0

    result = []

    alphabet = list(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    )

    for row in square:

        new_row = []

        for value in row:

            if value not in mapping:
                mapping[value] = alphabet[
                    next_symbol
                ]
                next_symbol += 1

            new_row.append(
                mapping[value]
            )

        result.append(new_row)

    return result


def structural_fingerprint(
    question: dict
) -> str:

    normalized = normalize_symbols(
        question["solution_grid"]
    )

    payload = {
        "size": question["size"],
        "solution": normalized,
        "missing_positions": sorted(
            question["missing_positions"]
        ),
    }

    return _hash(payload)


def answer_fingerprint(
    question: dict
) -> str:

    return _hash({
        "size": question["size"],
        "missing_positions": question[
            "missing_positions"
        ],
        "answers": question[
            "correct_answers"
        ],
    })
