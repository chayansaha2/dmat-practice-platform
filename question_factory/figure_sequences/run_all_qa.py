"""
Master QA Runner for the Figure Sequence Question Bank.

Purpose:
    Run all analysis/validation tools in one command.

IMPORTANT:
    This script is ANALYSIS ONLY.
    It does NOT generate, modify, delete, or rewrite questions.

Usage:
    python run_all_qa.py

Optional:
    python run_all_qa.py --bank data/figure_sequence_bank.jsonl
    python run_all_qa.py --strict-visual
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

DEFAULT_BANK = (
    BASE_DIR
    / "data"
    / "figure_sequence_bank.jsonl"
)


# ---------------------------------------------------------------------
# QA COMPONENTS
# ---------------------------------------------------------------------

QA_TOOLS = [
    ("Bank Analyzer", "bank_analyzer.py"),
    ("Attribute Diversity", "attribute_diversity.py"),
    ("Visual Similarity", "visual_similarity.py"),
    ("Family Diversity", "family_diversity.py"),
    ("Difficulty Validation", "difficulty_validator.py"),
    ("Rendering Validation", "render_validation.py"),
]


# ---------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------

def print_header(title: str) -> None:
    print()
    print("=" * 72)
    print(title)
    print("=" * 72)


def run_tool(
    name: str,
    script: Path,
    bank_path: Path,
) -> tuple[bool, str]:
    """
    Run one QA script.

    Returns:
        (success, output)
    """

    if not script.exists():
        return False, f"Missing QA script: {script}"

    command = [
        sys.executable,
        str(script),
        "--bank",
        str(bank_path),
    ]

    try:
        result = subprocess.run(
            command,
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
        )

    except Exception as exc:
        return False, f"Could not execute {name}: {exc}"

    output = ""

    if result.stdout:
        output += result.stdout

    if result.stderr:
        if output and not output.endswith("\n"):
            output += "\n"
        output += result.stderr

    # Exit code is the primary failure signal.
    success = result.returncode == 0

    return success, output.strip()


def classify_output(
    name: str,
    success: bool,
    output: str,
    strict_visual: bool = False,
) -> str:
    """
    Convert a QA tool result into a master-QA status.

    Visual similarity may intentionally report REVIEW_RECOMMENDED
    while still exiting successfully.
    """

    if not success:
        return "FAIL"

    upper = output.upper()

    if name == "Visual Similarity":
        if "REVIEW_RECOMMENDED" in upper:
            if strict_visual:
                return "FAIL"

            return "PASS_WITH_REVIEW"

        if "[PASS]" in upper:
            return "PASS"

    if "FAIL" in upper and "[PASS]" not in upper:
        return "FAIL"

    return "PASS"


def print_result_line(name: str, status: str) -> None:
    label = name.ljust(24)

    if status == "PASS":
        marker = "[PASS]"
    elif status == "PASS_WITH_REVIEW":
        marker = "[PASS + REVIEW]"
    else:
        marker = "[FAIL]"

    print(f"{label} {marker}")


# ---------------------------------------------------------------------
# MAIN QA RUNNER
# ---------------------------------------------------------------------

def main() -> int:

    parser = argparse.ArgumentParser(
        description="Run all Figure Sequence bank QA checks."
    )

    parser.add_argument(
        "--bank",
        type=str,
        default=str(DEFAULT_BANK),
        help="Path to the JSONL question bank.",
    )

    parser.add_argument(
        "--strict-visual",
        action="store_true",
        help=(
            "Treat REVIEW_RECOMMENDED from visual similarity "
            "as a final failure."
        ),
    )

    args = parser.parse_args()

    bank_path = Path(args.bank).resolve()

    print_header("FIGURE SEQUENCE BANK — MASTER QA")

    print(f"Bank : {bank_path}")
    print(f"Mode : ANALYSIS ONLY")
    print()

    # -----------------------------------------------------------------
    # BANK EXISTENCE
    # -----------------------------------------------------------------

    if not bank_path.exists():
        print("[FAIL] Bank file does not exist.")
        print()
        print("Expected:")
        print(f"    {bank_path}")
        return 1

    if bank_path.stat().st_size == 0:
        print("[FAIL] Bank file is empty.")
        return 1

    print("[PASS] Bank file found.")
    print(f"       Size: {bank_path.stat().st_size:,} bytes")

    results = []

    # -----------------------------------------------------------------
    # RUN QA TOOLS
    # -----------------------------------------------------------------

    for name, filename in QA_TOOLS:

        script = BASE_DIR / filename

        print_header(name.upper())

        success, output = run_tool(
            name=name,
            script=script,
            bank_path=bank_path,
        )

        status = classify_output(
            name=name,
            success=success,
            output=output,
            strict_visual=args.strict_visual,
        )

        results.append(
            {
                "name": name,
                "status": status,
                "output": output,
            }
        )

        if output:
            print(output)

        print()

        print_result_line(name, status)

    # -----------------------------------------------------------------
    # OPTIONAL BOUNDARY-BOUNCE DIAGNOSTIC
    # -----------------------------------------------------------------

    boundary_script = BASE_DIR / "boundary_bounce_inspector.py"

    if boundary_script.exists():

        print_header("BOUNDARY BOUNCE DIAGNOSTIC")

        success, output = run_tool(
            name="Boundary Bounce Inspector",
            script=boundary_script,
            bank_path=bank_path,
        )

        if output:
            print(output)

        print()

        if success:
            print("[INFO] Boundary-bounce diagnostic completed.")
        else:
            print("[WARN] Boundary-bounce diagnostic failed.")

        print(
            "[INFO] This diagnostic does not determine the final "
            "bank PASS/FAIL status."
        )

    # -----------------------------------------------------------------
    # FINAL SUMMARY
    # -----------------------------------------------------------------

    print_header("MASTER QA SUMMARY")

    for result in results:
        print_result_line(
            result["name"],
            result["status"],
        )

    print()

    failures = [
        result
        for result in results
        if result["status"] == "FAIL"
    ]

    reviews = [
        result
        for result in results
        if result["status"] == "PASS_WITH_REVIEW"
    ]

    # -----------------------------------------------------------------
    # FINAL RESULT
    # -----------------------------------------------------------------

    if failures:

        print("=" * 72)
        print("FINAL RESULT: FAIL")
        print("=" * 72)

        print()
        print("Failed components:")

        for result in failures:
            print(f"  - {result['name']}")

        print()
        print(
            "Do NOT scale the bank yet. Fix the failed QA component(s) "
            "and run the master QA again."
        )

        return 1

    if reviews:

        print("=" * 72)
        print("FINAL RESULT: PASS WITH REVIEW")
        print("=" * 72)

        print()
        print(
            "All mandatory validators passed, but one or more "
            "analysis tools requested manual review."
        )

        for result in reviews:
            print(f"  - {result['name']}")

        print()
        print(
            "The bank is technically valid. Review flagged pairs/"
            "items before large-scale generation."
        )

        return 0

    print("=" * 72)
    print("FINAL RESULT: PASS")
    print("=" * 72)

    print()
    print(
        "All Figure Sequence QA checks passed."
    )

    print(
        "The bank is ready for the next development stage."
    )

    return 0


# ---------------------------------------------------------------------
# ENTRY POINT
# ---------------------------------------------------------------------

if __name__ == "__main__":
    raise SystemExit(main())