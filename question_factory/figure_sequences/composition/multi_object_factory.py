"""
Original multi-object Figure Sequence generator.

Purpose:
    Generate richer non-verbal reasoning questions using multiple
    independently transforming visual objects.

This module does NOT copy external dMAT questions or diagrams.

Supported rule dimensions:
    - position
    - movement
    - rotation
    - colour
    - shape
    - orientation
    - size

Each generated question contains:
    - 4 visible sequence frames
    - 1 missing frame
    - 4 visual SVG answer options
    - deterministic correct answer
"""

from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass, asdict
from typing import List, Dict, Tuple


GRID = 5

COLOURS = {
    "blue": "#2563EB",
    "red": "#DC2626",
    "green": "#16A34A",
    "purple": "#7C3AED",
    "orange": "#EA580C",
    "teal": "#0F766E",
    "black": "#111827",
}

SHAPES = [
    "circle",
    "square",
    "triangle",
    "diamond",
]

ORIENTATIONS = [
    0,
    90,
    180,
    270,
]


@dataclass(frozen=True)
class VisualObject:
    x: int
    y: int
    shape: str
    colour: str
    rotation: int
    size: float


@dataclass(frozen=True)
class Rule:
    dx: int
    dy: int
    rotation_step: int
    colour_step: int
    shape_step: int
    size_step: float


def clamp(value: int, low: int = 0, high: int = GRID - 1) -> int:
    return max(low, min(high, value))


def colour_at(start_index: int, step: int, frame: int) -> str:
    names = list(COLOURS.keys())
    index = (start_index + step * frame) % len(names)
    return names[index]


def shape_at(start_index: int, step: int, frame: int) -> str:
    index = (start_index + step * frame) % len(SHAPES)
    return SHAPES[index]


def transform_object(
    obj: VisualObject,
    rule: Rule,
    frame: int,
) -> VisualObject:

    x = clamp(obj.x + rule.dx * frame)
    y = clamp(obj.y + rule.dy * frame)

    rotation = (
        obj.rotation +
        rule.rotation_step * frame
    ) % 360

    colour = obj.colour
    if rule.colour_step:
        colour = colour_at(
            list(COLOURS.keys()).index(obj.colour),
            rule.colour_step,
            frame,
        )

    shape = obj.shape
    if rule.shape_step:
        shape = shape_at(
            SHAPES.index(obj.shape),
            rule.shape_step,
            frame,
        )

    size = obj.size + rule.size_step * frame
    size = max(0.65, min(1.35, size))

    return VisualObject(
        x=x,
        y=y,
        shape=shape,
        colour=colour,
        rotation=rotation,
        size=round(size, 2),
    )


def svg_for_object(obj: VisualObject) -> str:
    """
    Render object directly into a 120x120 SVG.

    Position uses a visible 5x5 grid so movement is obvious.
    """

    cell = 19.2
    cx = 12 + obj.x * cell
    cy = 12 + obj.y * cell

    colour = COLOURS[obj.colour]

    scale = obj.size

    if obj.shape == "circle":
        r = 9 * scale
        shape = (
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" '
            f'r="{r:.2f}" fill="{colour}"/>'
        )

    elif obj.shape == "square":
        s = 16 * scale
        x = cx - s / 2
        y = cy - s / 2
        shape = (
            f'<rect x="{x:.2f}" y="{y:.2f}" '
            f'width="{s:.2f}" height="{s:.2f}" '
            f'rx="2" fill="{colour}"/>'
        )

    elif obj.shape == "triangle":
        r = 11 * scale
        points = [
            (cx, cy - r),
            (cx + r, cy + r),
            (cx - r, cy + r),
        ]
        points_text = " ".join(
            f"{x:.2f},{y:.2f}"
            for x, y in points
        )
        shape = (
            f'<polygon points="{points_text}" '
            f'fill="{colour}"/>'
        )

    elif obj.shape == "diamond":
        r = 11 * scale
        points_text = (
            f"{cx:.2f},{cy-r:.2f} "
            f"{cx+r:.2f},{cy:.2f} "
            f"{cx:.2f},{cy+r:.2f} "
            f"{cx-r:.2f},{cy:.2f}"
        )
        shape = (
            f'<polygon points="{points_text}" '
            f'fill="{colour}"/>'
        )

    else:
        shape = ""

    if obj.rotation:
        shape = (
            f'<g transform="rotate('
            f'{obj.rotation} {cx:.2f} {cy:.2f})">'
            f'{shape}</g>'
        )

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'width="120" height="120" viewBox="0 0 120 120">'
        '<rect width="120" height="120" fill="white"/>'
        f'{shape}'
        '</svg>'
    )


def svg_for_frame(objects: List[VisualObject]) -> str:
    """
    Render multiple objects into a single visual frame.
    """

    elements = []

    for obj in objects:
        cell = 19.2
        cx = 12 + obj.x * cell
        cy = 12 + obj.y * cell
        colour = COLOURS[obj.colour]
        scale = obj.size

        if obj.shape == "circle":
            r = 8 * scale
            element = (
                f'<circle cx="{cx:.2f}" cy="{cy:.2f}" '
                f'r="{r:.2f}" fill="{colour}"/>'
            )

        elif obj.shape == "square":
            s = 15 * scale
            element = (
                f'<rect x="{cx-s/2:.2f}" '
                f'y="{cy-s/2:.2f}" '
                f'width="{s:.2f}" height="{s:.2f}" '
                f'rx="2" fill="{colour}"/>'
            )

        elif obj.shape == "triangle":
            r = 10 * scale
            points = (
                f"{cx:.2f},{cy-r:.2f} "
                f"{cx+r:.2f},{cy+r:.2f} "
                f"{cx-r:.2f},{cy+r:.2f}"
            )
            element = (
                f'<polygon points="{points}" '
                f'fill="{colour}"/>'
            )

        else:
            r = 10 * scale
            points = (
                f"{cx:.2f},{cy-r:.2f} "
                f"{cx+r:.2f},{cy:.2f} "
                f"{cx:.2f},{cy+r:.2f} "
                f"{cx-r:.2f},{cy:.2f}"
            )
            element = (
                f'<polygon points="{points}" '
                f'fill="{colour}"/>'
            )

        if obj.rotation:
            element = (
                f'<g transform="rotate('
                f'{obj.rotation} {cx:.2f} {cy:.2f})">'
                f'{element}</g>'
            )

        elements.append(element)

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'width="120" height="120" viewBox="0 0 120 120">'
        '<rect width="120" height="120" fill="white"/>'
        + "".join(elements)
        + "</svg>"
    )


def signature(objects: List[VisualObject]) -> Tuple:
    return tuple(
        (
            obj.x,
            obj.y,
            obj.shape,
            obj.colour,
            obj.rotation,
            obj.size,
        )
        for obj in objects
    )


def make_option(
    objects: List[VisualObject],
    mutation: str,
    rng: random.Random,
) -> List[VisualObject]:

    result = list(objects)

    if mutation == "wrong_position":
        index = rng.randrange(len(result))
        obj = result[index]

        choices = [
            (x, y)
            for x in range(GRID)
            for y in range(GRID)
            if (x, y) != (obj.x, obj.y)
        ]

        x, y = rng.choice(choices)

        result[index] = VisualObject(
            x=x,
            y=y,
            shape=obj.shape,
            colour=obj.colour,
            rotation=obj.rotation,
            size=obj.size,
        )

    elif mutation == "wrong_rotation":
        index = rng.randrange(len(result))
        obj = result[index]

        rotation = (obj.rotation + 90) % 360

        result[index] = VisualObject(
            x=obj.x,
            y=obj.y,
            shape=obj.shape,
            colour=obj.colour,
            rotation=rotation,
            size=obj.size,
        )

    elif mutation == "wrong_colour":
        index = rng.randrange(len(result))
        obj = result[index]

        choices = [
            c for c in COLOURS
            if c != obj.colour
        ]

        result[index] = VisualObject(
            x=obj.x,
            y=obj.y,
            shape=obj.shape,
            colour=rng.choice(choices),
            rotation=obj.rotation,
            size=obj.size,
        )

    elif mutation == "wrong_shape":
        index = rng.randrange(len(result))
        obj = result[index]

        choices = [
            s for s in SHAPES
            if s != obj.shape
        ]

        result[index] = VisualObject(
            x=obj.x,
            y=obj.y,
            shape=rng.choice(choices),
            colour=obj.colour,
            rotation=obj.rotation,
            size=obj.size,
        )

    elif mutation == "wrong_object":
        index = rng.randrange(len(result))
        obj = result[index]

        result[index] = VisualObject(
            x=clamp(obj.x + rng.choice([-1, 1])),
            y=clamp(obj.y + rng.choice([-1, 1])),
            shape=obj.shape,
            colour=obj.colour,
            rotation=obj.rotation,
            size=obj.size,
        )

    return result


def choose_objects(rng: random.Random, count: int = 2):
    used = set()
    objects = []

    for _ in range(count):
        while True:
            x = rng.randrange(GRID)
            y = rng.randrange(GRID)

            if (x, y) not in used:
                used.add((x, y))
                break

        objects.append(
            VisualObject(
                x=x,
                y=y,
                shape=rng.choice(SHAPES),
                colour=rng.choice(list(COLOURS.keys())),
                rotation=rng.choice(ORIENTATIONS),
                size=1.0,
            )
        )

    return objects


def generate_question(
    seed: int | None = None,
    difficulty: str = "medium",
) -> Dict:

    rng = random.Random(seed)

    object_count = {
        "easy": 2,
        "medium": 2,
        "hard": 3,
    }.get(difficulty, 2)

    base_objects = choose_objects(
        rng,
        count=object_count,
    )

    if difficulty == "easy":
        rules = [
            Rule(1, 0, 0, 0, 0, 0),
            Rule(0, 1, 0, 0, 0, 0),
            Rule(1, 0, 90, 0, 0, 0),
        ]

    elif difficulty == "medium":
        rules = [
            Rule(1, 0, 90, 0, 0, 0),
            Rule(0, 1, 0, 1, 0, 0),
            Rule(1, 0, 0, 0, 1, 0),
            Rule(1, 1, 90, 0, 0, 0),
        ]

    else:
        rules = [
            Rule(1, 0, 90, 1, 0, 0),
            Rule(0, 1, 90, 0, 1, 0),
            Rule(1, 1, 90, 1, 0, 0),
            Rule(1, -1, 90, 0, 1, 0),
        ]

    rule = rng.choice(rules)

    frames = []

    for frame_index in range(5):
        frame = [
            transform_object(
                obj,
                rule,
                frame_index,
            )
            for obj in base_objects
        ]

        frames.append(frame)

    visible_frames = frames[:4]
    correct_frame = frames[4]

    mutations = [
        "wrong_position",
        "wrong_rotation",
        "wrong_colour",
        "wrong_shape",
    ]

    options = {}
    correct_letter = rng.choice(["A", "B", "C", "D"])

    options[correct_letter] = svg_for_frame(correct_frame)

    used_signatures = {
        signature(correct_frame)
    }

    letters = ["A", "B", "C", "D"]

    for letter, mutation in zip(
        [x for x in letters if x != correct_letter],
        mutations,
    ):
        candidate = make_option(
            correct_frame,
            mutation,
            rng,
        )

        # Ensure distractor is structurally different.
        attempts = 0

        while (
            signature(candidate) in used_signatures
            and attempts < 20
        ):
            candidate = make_option(
                correct_frame,
                mutation,
                rng,
            )
            attempts += 1

        used_signatures.add(signature(candidate))
        options[letter] = svg_for_frame(candidate)

    pattern_signature = {
        "family": "multi_object_composition",
        "difficulty": difficulty,
        "rule": asdict(rule),
        "objects": [
            {
                "shape": obj.shape,
                "colour": obj.colour,
                "rotation": obj.rotation,
            }
            for obj in base_objects
        ],
    }

    fingerprint_source = repr(
        (
            difficulty,
            [signature(frame) for frame in frames],
            options,
            correct_letter,
        )
    )

    fingerprint = hashlib.sha256(
        fingerprint_source.encode()
    ).hexdigest()

    return {
        "category": "figure_sequence",
        "difficulty": difficulty,
        "question_text": "Which figure comes next?",
        "pattern_family": "multi_object_composition",
        "sequence": [
            svg_for_frame(frame)
            for frame in visible_frames
        ],
        "sequence_figures": [
            [asdict(obj) for obj in frame]
            for frame in visible_frames
        ],
        "options": options,
        "correct_answer": correct_letter,
        "rule_signature": asdict(rule),
        "pattern_signature": pattern_signature,
        "fingerprint": fingerprint,
        "validation_status": "pending",
        "source_type": "original",
    }


if __name__ == "__main__":
    for difficulty in ["easy", "medium", "hard"]:
        question = generate_question(
            seed=20260915,
            difficulty=difficulty,
        )

        print("\n" + "=" * 80)
        print("DIFFICULTY:", difficulty)
        print("FAMILY:", question["pattern_family"])
        print("ANSWER:", question["correct_answer"])
        print("RULE:", question["rule_signature"])
        print("SEQUENCE FRAMES:", len(question["sequence"]))
        print("OPTIONS:", list(question["options"].keys()))
        print("FINGERPRINT:", question["fingerprint"][:16])
