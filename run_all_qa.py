from __future__ import annotations

import subprocess
import sys


CHECKS = [
    ("Master QA", ["python", "latin_master_qa.py"]),
    ("Bank Analyzer", ["python", "bank_analyzer.py"]),
    ("Diversity Analyzer", ["python", "diversity_analyzer.py"]),
]


def main():

    print("=" * 75)
    print("LATIN SQUARE COMPLETE QA")
    print("=" * 75)

    failures = []

    for name, command in CHECKS:

        print(
            f"\n{'=' * 75}\n"
            f"RUNNING: {name}\n"
            f"{'=' * 75}\n"
        )

        result = subprocess.run(
            command
        )

        if result.returncode != 0:

            failures.append(name)

    print(
        "\n" + "=" * 75
    )

    if failures:

        print(
            "[FAIL] QA FAILED"
        )

        print(
            "Failed checks:"
        )

        for failure in failures:
            print(
                f"  - {failure}"
            )

        raise SystemExit(1)

    print(
        "[PASS] ALL LATIN SQUARE QA PASSED"
    )

    print(
        "=" * 75
    )


if __name__ == "__main__":
    main()
