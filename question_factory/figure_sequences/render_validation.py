"""
render_validation.py

Rendering QA for the Figure Sequence question bank.

Uses the ACTUAL bank schema:

    sequence
        -> list of SVG strings

    options
        -> {"A": SVG, "B": SVG, "C": SVG, "D": SVG}

    sequence_figures
        -> list of structured figure dictionaries

    answer_figure
        -> structured figure dictionary

Analysis only:
    - Does NOT modify the bank
    - Does NOT regenerate questions
"""

from __future__ import annotations

import argparse
import html
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence
from xml.etree import ElementTree as ET


# ============================================================================
# PATHS
# ============================================================================

BASE_DIR = Path(__file__).resolve().parent

DEFAULT_BANK = (
    BASE_DIR
    / "data"
    / "figure_sequence_bank.jsonl"
)

REPORT_DIR = (
    BASE_DIR
    / "data"
    / "render_validation"
)


# ============================================================================
# EXPECTED VALUES
# ============================================================================

VALID_SHAPES = {
    "circle",
    "square",
    "triangle",
    "diamond",
    "hexagon",
}

VALID_COLOURS = {
    "blue",
    "red",
    "green",
    "orange",
    "purple",
    "black",
}

VALID_ROTATIONS = {
    0,
    90,
    180,
    270,
}

VALID_ORIENTATIONS = {
    "horizontal",
    "vertical",
    "diagonal_up",
    "diagonal_down",
    "horizontal_reverse",
    "vertical_reverse",
    "diagonal_up_reverse",
    "diagonal_down_reverse",
}

VALID_SIZES = {
    1,
    2,
    3,
}


# ============================================================================
# HELPERS
# ============================================================================

def get_attr(
    figure: Dict[str, Any],
    name: str,
    default: Any = None,
) -> Any:
    """
    Read an attribute from a structured figure.
    """

    if not isinstance(
        figure,
        dict,
    ):
        return default

    if name in figure:
        return figure[name]

    data = figure.get(
        "data"
    )

    if isinstance(
        data,
        dict,
    ):
        return data.get(
            name,
            default,
        )

    return default


def get_id(
    question: Dict[str, Any],
    index: int,
) -> str:
    """
    Get readable question identifier.
    """

    return str(
        question.get(
            "id"
        )
        or question.get(
            "question_id"
        )
        or f"Q{index + 1:03d}"
    )


# ============================================================================
# SVG VALIDATION
# ============================================================================

def validate_svg(
    svg: Any,
    label: str,
) -> List[str]:
    """
    Validate one SVG string.
    """

    errors = []

    if not isinstance(
        svg,
        str,
    ):

        errors.append(
            f"{label}: SVG is not a string"
        )

        return errors

    svg = svg.strip()

    if not svg:

        errors.append(
            f"{label}: empty SVG"
        )

        return errors

    if "<svg" not in svg.lower():

        errors.append(
            f"{label}: missing <svg> element"
        )

        return errors

    # ========================================================================
    # XML PARSE
    # ========================================================================

    try:

        root = ET.fromstring(
            svg
        )

    except ET.ParseError as exc:

        errors.append(
            f"{label}: malformed SVG: {exc}"
        )

        return errors

    # ========================================================================
    # ROOT
    # ========================================================================

    tag = root.tag

    if "}" in tag:

        tag = tag.split(
            "}",
            1,
        )[1]

    if tag.lower() != "svg":

        errors.append(
            f"{label}: root is "
            f"{tag!r}, expected svg"
        )

    # ========================================================================
    # DIMENSIONS
    # ========================================================================

    width = root.attrib.get(
        "width"
    )

    height = root.attrib.get(
        "height"
    )

    viewbox = root.attrib.get(
        "viewBox"
    )

    if not viewbox:

        if not width or not height:

            errors.append(
                f"{label}: missing viewBox "
                f"and width/height"
            )

    # ========================================================================
    # GEOMETRY
    # ========================================================================

    geometry_tags = {
        "circle",
        "rect",
        "polygon",
        "polyline",
        "line",
        "path",
        "ellipse",
    }

    geometry_count = 0

    for element in root.iter():

        element_tag = element.tag

        if "}" in element_tag:

            element_tag = (
                element_tag.split(
                    "}",
                    1,
                )[1]
            )

        if (
            element_tag.lower()
            in geometry_tags
        ):

            geometry_count += 1

    if geometry_count == 0:

        errors.append(
            f"{label}: no visible geometry"
        )

    return errors


# ============================================================================
# STRUCTURED FIGURE VALIDATION
# ============================================================================

def validate_figure(
    figure: Any,
    label: str,
) -> List[str]:
    """
    Validate structured Figure dictionary.
    """

    errors = []

    if not isinstance(
        figure,
        dict,
    ):

        errors.append(
            f"{label}: expected dictionary"
        )

        return errors

    # ------------------------------------------------------------------------
    # Shape
    # ------------------------------------------------------------------------

    shape = get_attr(
        figure,
        "shape",
    )

    if shape not in VALID_SHAPES:

        errors.append(
            f"{label}: invalid shape "
            f"{shape!r}"
        )

    # ------------------------------------------------------------------------
    # Colour
    # ------------------------------------------------------------------------

    colour = get_attr(
        figure,
        "colour",
    )

    if colour not in VALID_COLOURS:

        errors.append(
            f"{label}: invalid colour "
            f"{colour!r}"
        )

    # ------------------------------------------------------------------------
    # Rotation
    # ------------------------------------------------------------------------

    rotation = get_attr(
        figure,
        "rotation",
    )

    if rotation not in VALID_ROTATIONS:

        errors.append(
            f"{label}: invalid rotation "
            f"{rotation!r}"
        )

    # ------------------------------------------------------------------------
    # Size
    # ------------------------------------------------------------------------

    size = get_attr(
        figure,
        "size",
    )

    if size not in VALID_SIZES:

        errors.append(
            f"{label}: invalid size "
            f"{size!r}"
        )

    # ------------------------------------------------------------------------
    # Orientation
    # ------------------------------------------------------------------------

    orientation = get_attr(
        figure,
        "orientation",
    )

    if orientation not in VALID_ORIENTATIONS:

        errors.append(
            f"{label}: invalid orientation "
            f"{orientation!r}"
        )

    # ------------------------------------------------------------------------
    # Position
    # ------------------------------------------------------------------------

    x = get_attr(
        figure,
        "x",
    )

    y = get_attr(
        figure,
        "y",
    )

    if not isinstance(
        x,
        (int, float),
    ):

        errors.append(
            f"{label}: invalid x={x!r}"
        )

    elif not 0 <= x <= 4:

        errors.append(
            f"{label}: x outside 5x5 grid "
            f"x={x}"
        )

    if not isinstance(
        y,
        (int, float),
    ):

        errors.append(
            f"{label}: invalid y={y!r}"
        )

    elif not 0 <= y <= 4:

        errors.append(
            f"{label}: y outside 5x5 grid "
            f"y={y}"
        )

    return errors


# ============================================================================
# QUESTION VALIDATION
# ============================================================================

def validate_question(
    question: Dict[str, Any],
    index: int,
    output_dir: Path,
) -> Dict[str, Any]:
    """
    Validate one question according to the actual bank schema.
    """

    question_id = get_id(
        question,
        index,
    )

    family = (
        question.get(
            "pattern_family"
        )
        or "unknown"
    )

    difficulty = question.get(
        "difficulty",
        "unknown",
    )

    errors: List[str] = []
    warnings: List[str] = []

    # ========================================================================
    # GET ACTUAL DATA
    # ========================================================================

    sequence_svg = question.get(
        "sequence"
    )

    sequence_figures = question.get(
        "sequence_figures"
    )

    options = question.get(
        "options"
    )

    answer_figure = question.get(
        "answer_figure"
    )

    correct_answer = question.get(
        "correct_answer"
    )

    # ========================================================================
    # SEQUENCE
    # ========================================================================

    if not isinstance(
        sequence_svg,
        list,
    ):

        errors.append(
            "sequence must be a list of SVG strings"
        )

        sequence_svg = []

    if not isinstance(
        sequence_figures,
        list,
    ):

        errors.append(
            "sequence_figures must be a list"
        )

        sequence_figures = []

    # Number of SVGs should match number of structured figures.
    if len(sequence_svg) != len(
        sequence_figures
    ):

        errors.append(
            "sequence SVG count "
            f"({len(sequence_svg)}) != "
            "sequence_figures count "
            f"({len(sequence_figures)})"
        )

    # Validate structured sequence.
    for position, figure in enumerate(
        sequence_figures,
        start=1,
    ):

        errors.extend(
            validate_figure(
                figure,
                (
                    f"{question_id} "
                    f"sequence_figures[{position}]"
                ),
            )
        )

    # Validate SVG sequence.
    for position, svg in enumerate(
        sequence_svg,
        start=1,
    ):

        errors.extend(
            validate_svg(
                svg,
                (
                    f"{question_id} "
                    f"sequence[{position}]"
                ),
            )
        )

    # ========================================================================
    # OPTIONS
    # ========================================================================

    if not isinstance(
        options,
        dict,
    ):

        errors.append(
            "options must be a dictionary"
        )

        options = {}

    option_labels = list(
        options.keys()
    )

    if set(
        option_labels
    ) != {
        "A",
        "B",
        "C",
        "D",
    }:

        errors.append(
            "options must contain exactly "
            "A, B, C and D"
        )

    for label in (
        "A",
        "B",
        "C",
        "D",
    ):

        if label not in options:
            continue

        errors.extend(
            validate_svg(
                options[label],
                (
                    f"{question_id} "
                    f"option {label}"
                ),
            )
        )

    # ========================================================================
    # ANSWER
    # ========================================================================

    if correct_answer not in {
        "A",
        "B",
        "C",
        "D",
    }:

        errors.append(
            f"{question_id}: invalid "
            f"correct_answer="
            f"{correct_answer!r}"
        )

    errors.extend(
        validate_figure(
            answer_figure,
            f"{question_id} answer_figure",
        )
    )

    # ========================================================================
    # ANSWER SVG / OPTION CONSISTENCY
    # ========================================================================

    if (
        correct_answer in options
        and isinstance(
            answer_figure,
            dict,
        )
    ):

        # We don't compare raw SVG strings here.
        #
        # Rendering can be semantically identical while
        # having harmless serialization differences.
        #
        # The structured answer figure is therefore checked
        # against the option's SVG existence only.
        #
        # Full semantic matching is handled by the existing
        # question validation pipeline.

        if not isinstance(
            options[
                correct_answer
            ],
            str,
        ):

            errors.append(
                f"{question_id}: correct "
                f"option is not an SVG string"
            )

    # ========================================================================
    # RENDERED SVG DUPLICATES
    # ========================================================================

    all_svg = list(
        sequence_svg
    )

    all_svg.extend(
        options.get(
            label
        )
        for label in (
            "A",
            "B",
            "C",
            "D",
        )
        if label in options
    )

    svg_counter = Counter(
        all_svg
    )

    duplicate_count = sum(
        count - 1
        for count in svg_counter.values()
        if count > 1
    )

    if duplicate_count:

        warnings.append(
            f"{question_id}: "
            f"{duplicate_count} exact "
            f"duplicate SVG instance(s)"
        )

    # ========================================================================
    # SAVE SVG FILES
    # ========================================================================

    safe_id = re.sub(
        r"[^A-Za-z0-9_.-]",
        "_",
        question_id,
    )

    question_dir = (
        output_dir
        / safe_id
    )

    question_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Sequence.
    for position, svg in enumerate(
        sequence_svg,
        start=1,
    ):

        if isinstance(
            svg,
            str,
        ):

            (
                question_dir
                / f"sequence_{position}.svg"
            ).write_text(
                svg,
                encoding="utf-8",
            )

    # Options.
    for label in (
        "A",
        "B",
        "C",
        "D",
    ):

        svg = options.get(
            label
        )

        if isinstance(
            svg,
            str,
        ):

            (
                question_dir
                / f"option_{label}.svg"
            ).write_text(
                svg,
                encoding="utf-8",
            )

    return {
        "id":
            question_id,

        "family":
            family,

        "difficulty":
            difficulty,

        "sequence_count":
            len(sequence_svg),

        "structured_sequence_count":
            len(sequence_figures),

        "option_count":
            len(options),

        "correct_answer":
            correct_answer,

        "duplicate_svg_count":
            duplicate_count,

        "errors":
            errors,

        "warnings":
            warnings,

        "status":
            (
                "PASS"
                if not errors
                else "FAIL"
            ),
    }


# ============================================================================
# HTML REPORT
# ============================================================================

def build_html_report(
    results: Sequence[Dict[str, Any]],
    output_dir: Path,
) -> Path:
    """
    Build HTML QA report.
    """

    report_path = (
        output_dir
        / "render_validation_report.html"
    )

    passed = sum(
        result["status"] == "PASS"
        for result in results
    )

    failed = len(results) - passed

    rows = []

    for result in results:

        question_id = html.escape(
            str(
                result["id"]
            )
        )

        family = html.escape(
            str(
                result["family"]
            )
        )

        difficulty = html.escape(
            str(
                result["difficulty"]
            )
        )

        status = result[
            "status"
        ]

        errors = "<br>".join(
            html.escape(
                error
            )
            for error in result[
                "errors"
            ]
        )

        warnings = "<br>".join(
            html.escape(
                warning
            )
            for warning in result[
                "warnings"
            ]
        )

        rows.append(
            f"""
<tr>
<td>{question_id}</td>
<td>{family}</td>
<td>{difficulty}</td>
<td>{result['sequence_count']}</td>
<td>{result['option_count']}</td>
<td>{result['correct_answer']}</td>
<td>{status}</td>
<td>{errors}</td>
<td>{warnings}</td>
</tr>
"""
        )

    content = f"""
<!DOCTYPE html>

<html lang="en">

<head>

<meta charset="UTF-8">

<title>
dMAT Figure Sequence Render Validation
</title>

<style>

body {{
    font-family:
        Arial,
        Helvetica,
        sans-serif;

    margin: 30px;

    background: #f7f7f7;

    color: #222;
}}

h1 {{
    margin-bottom: 5px;
}}

.summary {{
    display: flex;

    gap: 15px;

    margin: 20px 0;
}}

.card {{
    background: white;

    padding: 15px;

    border:
        1px solid #ddd;

    border-radius: 8px;
}}

table {{
    width: 100%;

    border-collapse:
        collapse;

    background: white;
}}

th,
td {{
    border:
        1px solid #ddd;

    padding: 8px;

    text-align: left;

    vertical-align: top;
}}

th {{
    background: #eee;
}}

.note {{
    background: white;

    padding: 15px;

    margin-bottom: 20px;

    border:
        1px solid #ddd;
}}

</style>

</head>

<body>

<h1>
dMAT Figure Sequence Render Validation
</h1>

<div class="note">

This is an analysis-only report.
The original question bank was not modified.

The bank uses SVG strings in
<code>sequence</code> and <code>options</code>,
with structured Figure objects in
<code>sequence_figures</code> and
<code>answer_figure</code>.

</div>

<div class="summary">

<div class="card">
<strong>Total</strong><br>
{len(results)}
</div>

<div class="card">
<strong>PASS</strong><br>
{passed}
</div>

<div class="card">
<strong>FAIL</strong><br>
{failed}
</div>

</div>

<table>

<thead>

<tr>
<th>ID</th>
<th>Family</th>
<th>Difficulty</th>
<th>Sequence</th>
<th>Options</th>
<th>Answer</th>
<th>Status</th>
<th>Errors</th>
<th>Warnings</th>
</tr>

</thead>

<tbody>

{"".join(rows)}

</tbody>

</table>

</body>

</html>
"""

    report_path.write_text(
        content,
        encoding="utf-8",
    )

    return report_path


# ============================================================================
# LOAD BANK
# ============================================================================

def load_bank(
    path: Path,
) -> List[Dict[str, Any]]:
    """
    Load JSONL bank.
    """

    if not path.exists():

        raise FileNotFoundError(
            f"Bank not found: {path}"
        )

    questions = []

    with path.open(
        "r",
        encoding="utf-8",
    ) as handle:

        for line_number, line in enumerate(
            handle,
            start=1,
        ):

            line = line.strip()

            if not line:
                continue

            try:

                question = json.loads(
                    line
                )

            except json.JSONDecodeError as exc:

                print(
                    f"[WARNING] Invalid JSON "
                    f"line {line_number}: "
                    f"{exc}"
                )

                continue

            if isinstance(
                question,
                dict,
            ):

                questions.append(
                    question
                )

    return questions


# ============================================================================
# MAIN
# ============================================================================

def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Validate Figure Sequence "
            "SVG rendering."
        )
    )

    parser.add_argument(
        "--bank",
        type=Path,
        default=DEFAULT_BANK,
        help="Path to figure_sequence_bank.jsonl",
    )

    parser.add_argument(
        "--family",
        type=str,
        default=None,
        help="Analyze only one family.",
    )

    parser.add_argument(
        "--open-report",
        action="store_true",
        help="Open HTML report.",
    )

    args = parser.parse_args()

    print(
        "=" * 84
    )

    print(
        "FIGURE SEQUENCE RENDER VALIDATION"
    )

    print(
        "=" * 84
    )

    print()
    print(
        f"Bank: {args.bank}"
    )

    # ========================================================================
    # LOAD
    # ========================================================================

    try:

        questions = load_bank(
            args.bank
        )

    except FileNotFoundError as exc:

        print(
            f"[ERROR] {exc}"
        )

        return 1

    # ========================================================================
    # SELECT
    # ========================================================================

    selected = []

    for index, question in enumerate(
        questions
    ):

        if args.family:

            family = (
                question.get(
                    "pattern_family"
                )
                or "unknown"
            )

            if family != args.family:
                continue

        selected.append(
            (
                index,
                question,
            )
        )

    if not selected:

        print(
            "[ERROR] No questions found."
        )

        return 1

    print()
    print(
        f"Questions selected : "
        f"{len(selected)}"
    )

    # ========================================================================
    # OUTPUT
    # ========================================================================

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # ========================================================================
    # VALIDATE
    # ========================================================================

    results = []

    for number, (
        index,
        question,
    ) in enumerate(
        selected,
        start=1,
    ):

        print(
            f"\rValidating "
            f"{number}/{len(selected)}...",
            end="",
            flush=True,
        )

        result = validate_question(
            question,
            index,
            REPORT_DIR,
        )

        results.append(
            result
        )

    print()

    # ========================================================================
    # DETAILS
    # ========================================================================

    print()
    print(
        "-" * 84
    )

    for result in results:

        print(
            f"{result['id']:<12} "
            f"{result['family']:<30} "
            f"{result['difficulty']:<8} "
            f"{result['status']}"
        )

        for error in result[
            "errors"
        ]:

            print(
                f"    ERROR: {error}"
            )

        for warning in result[
            "warnings"
        ]:

            print(
                f"    WARNING: {warning}"
            )

    # ========================================================================
    # SUMMARY
    # ========================================================================

    total = len(
        results
    )

    passed = sum(
        result["status"] == "PASS"
        for result in results
    )

    failed = (
        total
        - passed
    )

    warning_questions = sum(
        bool(
            result["warnings"]
        )
        for result in results
    )

    duplicate_svg_instances = sum(
        result[
            "duplicate_svg_count"
        ]
        for result in results
    )

    print()
    print(
        "=" * 84
    )

    print(
        "RENDER VALIDATION SUMMARY"
    )

    print(
        "=" * 84
    )

    print()
    print(
        f"Questions analyzed      : "
        f"{total}"
    )

    print(
        f"PASS                    : "
        f"{passed}"
    )

    print(
        f"FAIL                    : "
        f"{failed}"
    )

    print(
        f"Questions with warnings : "
        f"{warning_questions}"
    )

    print(
        f"Duplicate SVG instances : "
        f"{duplicate_svg_instances}"
    )

    # ========================================================================
    # HTML
    # ========================================================================

    report_path = build_html_report(
        results,
        REPORT_DIR,
    )

    print()
    print(
        f"HTML report             : "
        f"{report_path}"
    )

    # ========================================================================
    # STATUS
    # ========================================================================

    print()

    if failed:

        print(
            "[FAIL] Rendering validation "
            "found errors."
        )

    elif warning_questions:

        print(
            "[PASS WITH WARNINGS] "
            "Rendering validation passed."
        )

    else:

        print(
            "[PASS] Rendering validation "
            "completed successfully."
        )

    print()
    print(
        "ANALYSIS COMPLETE"
    )

    # ========================================================================
    # OPEN
    # ========================================================================

    if args.open_report:

        import webbrowser

        webbrowser.open(
            report_path.resolve().as_uri()
        )

    return (
        0
        if not failed
        else 1
    )


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":

    raise SystemExit(
        main()
    )