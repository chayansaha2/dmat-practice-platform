from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
import hashlib


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_rotation(rotation: int) -> int:
    """
    Convert any rotation value to the canonical
    0 / 90 / 180 / 270 representation.
    """
    return rotation % 360


def normalize_movement(
    movement: Optional[Tuple[int, int]],
) -> Optional[Tuple[int, int]]:
    """
    Normalize movement into a simple canonical direction.

    Examples:
        (5, 0)   -> (1, 0)
        (-3, 0)  -> (-1, 0)
        (0, 7)   -> (0, 1)
    """

    if movement is None:
        return None

    dx, dy = movement

    dx = 0 if dx == 0 else (1 if dx > 0 else -1)
    dy = 0 if dy == 0 else (1 if dy > 0 else -1)

    return dx, dy


def normalize_cycle(
    cycle: Optional[Tuple[Any, ...]],
) -> Optional[Tuple[Any, ...]]:
    """
    Remove a repeated closing value.

    Example:
        ("red", "blue", "green", "red")
        becomes
        ("red", "blue", "green")
    """

    if not cycle:
        return None

    values = tuple(cycle)

    if len(values) > 1 and values[0] == values[-1]:
        values = values[:-1]

    return values


# ============================================================
# RULE FINGERPRINT
# ============================================================

def rule_fingerprint(
    rules: Any,
) -> Tuple:

    movement = normalize_movement(
        getattr(rules, "movement", None)
    )

    rotation_step = getattr(
        rules,
        "rotation_step",
        None,
    )

    if rotation_step is not None:
        rotation_step = normalize_rotation(
            rotation_step
        )

    colour_cycle = normalize_cycle(
        getattr(rules, "colour_cycle", None)
    )

    orientation_cycle = normalize_cycle(
        getattr(rules, "orientation_cycle", None)
    )

    shape_cycle = normalize_cycle(
        getattr(rules, "shape_cycle", None)
    )

    size_step = getattr(
        rules,
        "size_step",
        None,
    )

    boundary = getattr(
        rules,
        "boundary",
        "stop",
    )

    return (
        movement,
        rotation_step,
        colour_cycle,
        size_step,
        orientation_cycle,
        shape_cycle,
        boundary,
    )


# ============================================================
# FIGURE FINGERPRINT
# ============================================================

def figure_fingerprint(
    figure: Any,
) -> Tuple:

    return (
        getattr(figure, "shape", None),
        getattr(figure, "x", None),
        getattr(figure, "y", None),
        normalize_rotation(
            getattr(
                figure,
                "rotation",
                0,
            )
        ),
        getattr(figure, "size", None),
        getattr(figure, "colour", None),
        getattr(
            figure,
            "orientation",
            None,
        ),
    )


# ============================================================
# SEQUENCE FINGERPRINT
# ============================================================

def sequence_fingerprint(
    sequence: Iterable[Any],
) -> Tuple:

    return tuple(
        figure_fingerprint(
            figure
        )
        for figure in sequence
    )


# ============================================================
# COMPLETE PATTERN FINGERPRINT
# ============================================================

def pattern_fingerprint(
    sequence: Iterable[Any],
    answer: Any,
    rules: Any = None,
    difficulty: Optional[str] = None,
) -> Tuple:

    sequence_fp = sequence_fingerprint(
        sequence
    )

    answer_fp = figure_fingerprint(
        answer
    )

    rules_fp = (
        rule_fingerprint(rules)
        if rules is not None
        else None
    )

    return (
        sequence_fp,
        answer_fp,
        rules_fp,
        difficulty,
    )


# ============================================================
# HASH FINGERPRINT
# ============================================================

def fingerprint_hash(
    fingerprint: Tuple,
) -> str:

    raw = repr(
        fingerprint
    ).encode("utf-8")

    return hashlib.sha256(
        raw
    ).hexdigest()


# ============================================================
# PATTERN REGISTRY
# ============================================================

@dataclass
class PatternRegistry:

    exact_patterns: Set[str]
    rule_patterns: Set[Tuple]
    family_patterns: Set[str]

    def __init__(self) -> None:

        self.exact_patterns = set()

        self.rule_patterns = set()

        self.family_patterns = set()

    # ========================================================
    # EXACT PATTERN
    # ========================================================

    def contains_exact(
        self,
        sequence: Iterable[Any],
        answer: Any,
        rules: Any = None,
        difficulty: Optional[str] = None,
    ) -> bool:

        fingerprint = pattern_fingerprint(
            sequence=sequence,
            answer=answer,
            rules=rules,
            difficulty=difficulty,
        )

        hashed = fingerprint_hash(
            fingerprint
        )

        return hashed in self.exact_patterns

    # ========================================================
    # ADD EXACT PATTERN
    # ========================================================

    def add_exact(
        self,
        sequence: Iterable[Any],
        answer: Any,
        rules: Any = None,
        difficulty: Optional[str] = None,
    ) -> str:

        fingerprint = pattern_fingerprint(
            sequence=sequence,
            answer=answer,
            rules=rules,
            difficulty=difficulty,
        )

        hashed = fingerprint_hash(
            fingerprint
        )

        self.exact_patterns.add(
            hashed
        )

        return hashed

    # ========================================================
    # RULE DUPLICATE
    # ========================================================

    def contains_rule(
        self,
        rules: Any,
    ) -> bool:

        return (
            rule_fingerprint(rules)
            in self.rule_patterns
        )

    def add_rule(
        self,
        rules: Any,
    ) -> None:

        self.rule_patterns.add(
            rule_fingerprint(rules)
        )

    # ========================================================
    # FAMILY DUPLICATE
    # ========================================================

    def contains_family(
        self,
        family: str,
    ) -> bool:

        return family in self.family_patterns

    def add_family(
        self,
        family: str,
    ) -> None:

        self.family_patterns.add(
            family
        )

    # ========================================================
    # SIZE
    # ========================================================

    def exact_count(self) -> int:

        return len(
            self.exact_patterns
        )

    def rule_count(self) -> int:

        return len(
            self.rule_patterns
        )

    def family_count(self) -> int:

        return len(
            self.family_patterns
        )

    # ========================================================
    # CLEAR
    # ========================================================

    def clear(self) -> None:

        self.exact_patterns.clear()

        self.rule_patterns.clear()

        self.family_patterns.clear()


# ============================================================
# PATTERN COMPARISON
# ============================================================

def are_exact_duplicates(
    sequence_a: Iterable[Any],
    answer_a: Any,
    sequence_b: Iterable[Any],
    answer_b: Any,
) -> bool:

    return (
        sequence_fingerprint(sequence_a)
        ==
        sequence_fingerprint(sequence_b)
        and
        figure_fingerprint(answer_a)
        ==
        figure_fingerprint(answer_b)
    )


def are_rule_duplicates(
    rules_a: Any,
    rules_b: Any,
) -> bool:

    return (
        rule_fingerprint(rules_a)
        ==
        rule_fingerprint(rules_b)
    )


# ============================================================
# STRUCTURAL PATTERN SIGNATURE
# ============================================================

def structural_signature(
    sequence: List[Any],
    answer: Any,
) -> Tuple:

    """
    Creates a structural representation that focuses on
    transformations rather than absolute starting values.

    This helps us detect patterns that are effectively the
    same transformation even if the starting figure differs.
    """

    figures = list(sequence)

    if not figures:
        return ()

    movement_pattern = []

    rotation_pattern = []

    colour_pattern = []

    shape_pattern = []

    size_pattern = []

    orientation_pattern = []

    # --------------------------------------------------------
    # Movement differences
    # --------------------------------------------------------

    for previous, current in zip(
        figures,
        figures[1:],
    ):

        dx = (
            getattr(current, "x", 0)
            -
            getattr(previous, "x", 0)
        )

        dy = (
            getattr(current, "y", 0)
            -
            getattr(previous, "y", 0)
        )

        movement_pattern.append(
            normalize_movement(
                (dx, dy)
            )
        )

    # Include movement to answer
    if figures:

        previous = figures[-1]

        dx = (
            getattr(answer, "x", 0)
            -
            getattr(previous, "x", 0)
        )

        dy = (
            getattr(answer, "y", 0)
            -
            getattr(previous, "y", 0)
        )

        movement_pattern.append(
            normalize_movement(
                (dx, dy)
            )
        )

    # --------------------------------------------------------
    # Rotation differences
    # --------------------------------------------------------

    all_figures = figures + [answer]

    for previous, current in zip(
        all_figures,
        all_figures[1:],
    ):

        previous_rotation = normalize_rotation(
            getattr(
                previous,
                "rotation",
                0,
            )
        )

        current_rotation = normalize_rotation(
            getattr(
                current,
                "rotation",
                0,
            )
        )

        difference = (
            current_rotation
            -
            previous_rotation
        ) % 360

        rotation_pattern.append(
            difference
        )

    # --------------------------------------------------------
    # Colour transitions
    # --------------------------------------------------------

    for previous, current in zip(
        all_figures,
        all_figures[1:],
    ):

        colour_pattern.append(
            (
                getattr(
                    previous,
                    "colour",
                    None,
                ),
                getattr(
                    current,
                    "colour",
                    None,
                ),
            )
        )

    # --------------------------------------------------------
    # Shape transitions
    # --------------------------------------------------------

    for previous, current in zip(
        all_figures,
        all_figures[1:],
    ):

        shape_pattern.append(
            (
                getattr(
                    previous,
                    "shape",
                    None,
                ),
                getattr(
                    current,
                    "shape",
                    None,
                ),
            )
        )

    # --------------------------------------------------------
    # Size transitions
    # --------------------------------------------------------

    for previous, current in zip(
        all_figures,
        all_figures[1:],
    ):

        size_pattern.append(
            (
                getattr(
                    previous,
                    "size",
                    None,
                ),
                getattr(
                    current,
                    "size",
                    None,
                ),
            )
        )

    # --------------------------------------------------------
    # Orientation transitions
    # --------------------------------------------------------

    for previous, current in zip(
        all_figures,
        all_figures[1:],
    ):

        orientation_pattern.append(
            (
                getattr(
                    previous,
                    "orientation",
                    None,
                ),
                getattr(
                    current,
                    "orientation",
                    None,
                ),
            )
        )

    return (
        tuple(movement_pattern),
        tuple(rotation_pattern),
        tuple(colour_pattern),
        tuple(shape_pattern),
        tuple(size_pattern),
        tuple(orientation_pattern),
        len(sequence),
    )


# ============================================================
# STRUCTURAL HASH
# ============================================================

def structural_hash(
    sequence: List[Any],
    answer: Any,
) -> str:

    signature = structural_signature(
        sequence,
        answer,
    )

    raw = repr(
        signature
    ).encode("utf-8")

    return hashlib.sha256(
        raw
    ).hexdigest()


# ============================================================
# STRUCTURAL REGISTRY
# ============================================================

@dataclass
class StructuralRegistry:

    patterns: Set[str]

    def __init__(self) -> None:

        self.patterns = set()

    def contains(
        self,
        sequence: List[Any],
        answer: Any,
    ) -> bool:

        hashed = structural_hash(
            sequence,
            answer,
        )

        return hashed in self.patterns

    def add(
        self,
        sequence: List[Any],
        answer: Any,
    ) -> str:

        hashed = structural_hash(
            sequence,
            answer,
        )

        self.patterns.add(
            hashed
        )

        return hashed

    def count(self) -> int:

        return len(
            self.patterns
        )


# ============================================================
# COMPLETE UNIQUENESS ENGINE
# ============================================================

class UniquenessEngine:

    def __init__(self) -> None:

        self.registry = PatternRegistry()

        self.structural_registry = (
            StructuralRegistry()
        )

    # ========================================================
    # CHECK EXACT
    # ========================================================

    def is_exact_duplicate(
        self,
        sequence: Iterable[Any],
        answer: Any,
        rules: Any = None,
        difficulty: Optional[str] = None,
    ) -> bool:

        return self.registry.contains_exact(
            sequence=sequence,
            answer=answer,
            rules=rules,
            difficulty=difficulty,
        )

    # ========================================================
    # CHECK STRUCTURAL
    # ========================================================

    def is_structural_duplicate(
        self,
        sequence: List[Any],
        answer: Any,
    ) -> bool:

        return self.structural_registry.contains(
            sequence,
            answer,
        )

    # ========================================================
    # CHECK RULE
    # ========================================================

    def is_rule_duplicate(
        self,
        rules: Any,
    ) -> bool:

        return self.registry.contains_rule(
            rules
        )

    # ========================================================
    # CHECK COMPLETE
    # ========================================================

    def is_unique(
        self,
        sequence: List[Any],
        answer: Any,
        rules: Any = None,
        difficulty: Optional[str] = None,
        reject_same_rule: bool = False,
    ) -> Tuple[bool, List[str]]:

        reasons = []

        # Exact duplicate
        if self.is_exact_duplicate(
            sequence,
            answer,
            rules,
            difficulty,
        ):

            reasons.append(
                "exact_duplicate"
            )

        # Structural duplicate
        if self.is_structural_duplicate(
            sequence,
            answer,
        ):

            reasons.append(
                "structural_duplicate"
            )

        # Optional rule-level duplicate
        if (
            reject_same_rule
            and rules is not None
            and self.is_rule_duplicate(rules)
        ):

            reasons.append(
                "same_rule"
            )

        return (
            len(reasons) == 0,
            reasons,
        )

    # ========================================================
    # REGISTER
    # ========================================================

    def register(
        self,
        sequence: List[Any],
        answer: Any,
        rules: Any = None,
        difficulty: Optional[str] = None,
    ) -> Dict[str, str]:

        exact_hash = (
            self.registry.add_exact(
                sequence=sequence,
                answer=answer,
                rules=rules,
                difficulty=difficulty,
            )
        )

        structural_hash_value = (
            self.structural_registry.add(
                sequence,
                answer,
            )
        )

        if rules is not None:

            self.registry.add_rule(
                rules
            )

        return {
            "exact_hash": exact_hash,
            "structural_hash": (
                structural_hash_value
            ),
        }

    # ========================================================
    # COUNTS
    # ========================================================

    def stats(self) -> Dict[str, int]:

        return {
            "exact_patterns": (
                self.registry.exact_count()
            ),
            "rule_patterns": (
                self.registry.rule_count()
            ),
            "structural_patterns": (
                self.structural_registry.count()
            ),
        }


# ============================================================
# TEST HELPERS
# ============================================================

def create_test_figure(
    shape: str,
    x: int,
    y: int,
    rotation: int = 0,
    size: int = 1,
    colour: str = "black",
    orientation: str = "horizontal",
):
    """
    Small local test object.

    We deliberately don't import Figure here so this module
    can be tested independently.
    """

    class TestFigure:

        def __init__(self):

            self.shape = shape
            self.x = x
            self.y = y
            self.rotation = rotation
            self.size = size
            self.colour = colour
            self.orientation = orientation

        def signature(self):

            return (
                self.shape,
                self.x,
                self.y,
                self.rotation,
                self.size,
                self.colour,
                self.orientation,
            )

    return TestFigure()


class TestRules:

    def __init__(
        self,
        movement=None,
        rotation_step=None,
        colour_cycle=None,
        size_step=None,
        orientation_cycle=None,
        shape_cycle=None,
        boundary="stop",
    ):

        self.movement = movement
        self.rotation_step = rotation_step
        self.colour_cycle = colour_cycle
        self.size_step = size_step
        self.orientation_cycle = (
            orientation_cycle
        )
        self.shape_cycle = shape_cycle
        self.boundary = boundary


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 60)
    print("dMAT FIGURE SEQUENCE UNIQUENESS ENGINE")
    print("=" * 60)

    engine = UniquenessEngine()

    # --------------------------------------------------------
    # Pattern 1
    # --------------------------------------------------------

    sequence_1 = [
        create_test_figure(
            "circle",
            0,
            2,
            colour="black",
        ),
        create_test_figure(
            "circle",
            1,
            2,
            colour="black",
        ),
        create_test_figure(
            "circle",
            2,
            2,
            colour="black",
        ),
    ]

    answer_1 = create_test_figure(
        "circle",
        3,
        2,
        colour="black",
    )

    rules_1 = TestRules(
        movement=(1, 0),
        boundary="stop",
    )

    # --------------------------------------------------------
    # First registration
    # --------------------------------------------------------

    unique, reasons = engine.is_unique(
        sequence_1,
        answer_1,
        rules_1,
        "easy",
    )

    print("\nPattern 1 before registration:")
    print("Unique:", unique)
    print("Reasons:", reasons)

    hashes = engine.register(
        sequence_1,
        answer_1,
        rules_1,
        "easy",
    )

    print("\nRegistered:")
    print(hashes)

    # --------------------------------------------------------
    # Exact duplicate
    # --------------------------------------------------------

    unique, reasons = engine.is_unique(
        sequence_1,
        answer_1,
        rules_1,
        "easy",
    )

    print("\nPattern 1 after registration:")
    print("Unique:", unique)
    print("Reasons:", reasons)

    # --------------------------------------------------------
    # Same structural pattern, different starting values
    # --------------------------------------------------------

    sequence_2 = [
        create_test_figure(
            "square",
            0,
            1,
            colour="blue",
        ),
        create_test_figure(
            "square",
            1,
            1,
            colour="blue",
        ),
        create_test_figure(
            "square",
            2,
            1,
            colour="blue",
        ),
    ]

    answer_2 = create_test_figure(
        "square",
        3,
        1,
        colour="blue",
    )

    rules_2 = TestRules(
        movement=(1, 0),
        boundary="stop",
    )

    unique, reasons = engine.is_unique(
        sequence_2,
        answer_2,
        rules_2,
        "easy",
    )

    print("\nPattern 2:")
    print("Unique:", unique)
    print("Reasons:", reasons)

    # --------------------------------------------------------
    # Different structural pattern
    # --------------------------------------------------------

    sequence_3 = [
        create_test_figure(
            "circle",
            0,
            2,
            rotation=0,
            colour="black",
        ),
        create_test_figure(
            "circle",
            1,
            2,
            rotation=90,
            colour="blue",
        ),
        create_test_figure(
            "circle",
            2,
            2,
            rotation=180,
            colour="green",
        ),
    ]

    answer_3 = create_test_figure(
        "circle",
        3,
        2,
        rotation=270,
        colour="red",
    )

    rules_3 = TestRules(
        movement=(1, 0),
        rotation_step=90,
        colour_cycle=(
            "black",
            "blue",
            "green",
        ),
        boundary="stop",
    )

    unique, reasons = engine.is_unique(
        sequence_3,
        answer_3,
        rules_3,
        "medium",
    )

    print("\nPattern 3:")
    print("Unique:", unique)
    print("Reasons:", reasons)

    # --------------------------------------------------------
    # Register Pattern 3
    # --------------------------------------------------------

    if unique:

        engine.register(
            sequence_3,
            answer_3,
            rules_3,
            "medium",
        )

        print(
            "Pattern 3 registered successfully."
        )

    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("ENGINE STATISTICS")
    print("=" * 60)

    stats = engine.stats()

    for key, value in stats.items():

        print(
            f"{key}: {value}"
        )

    print("\n" + "=" * 60)
    print("UNIQUENESS ENGINE TEST COMPLETE")
    print("=" * 60)