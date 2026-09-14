"""
dMAT Figure Sequence Engine
Core Figure Object
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Figure:
    """
    Represents one figure in a sequence.

    Every property is explicit so the generator
    can later create, compare, validate and render
    figures deterministically.
    """

    shape: str
    x: int
    y: int

    rotation: int = 0
    size: int = 1
    colour: str = "black"
    orientation: str = "horizontal"

    def signature(self) -> tuple:
        """
        Unique structural representation of this figure.
        Used later for duplicate detection.
        """
        return (
            self.shape,
            self.x,
            self.y,
            self.rotation % 360,
            self.size,
            self.colour,
            self.orientation,
        )


# Supported values for the generator.
SHAPES = (
    "circle",
    "square",
    "triangle",
    "diamond",
    "hexagon",
)

COLOURS = (
    "black",
    "blue",
    "green",
    "orange",
    "purple",
)

ORIENTATIONS = (
    "horizontal",
    "vertical",
)

ROTATIONS = (
    0,
    45,
    90,
    135,
    180,
    225,
    270,
    315,
)
