import json
from pathlib import Path
from collections import Counter
import re


BASE = Path(__file__).resolve().parent
BANK = BASE / "data" / "general_academic_bank.jsonl"


def normalize(text):
    text = text.lower()
    text = re.sub(r"\b\d+(?:\.\d+)?\b", "<NUM>", text)
    text = re.sub(r"[^a-z<>]+", " ", text)
    return " ".join(text.split())


def main():

    if not BANK.exists():
        print("Bank does not exist.")
        return

    rows = []

    with BANK.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))

    fps = Counter()
    templates = Counter()
    domains = Counter()
    topics = Counter()
    difficulties = Counter()

    errors = []

    for i, q in enumerate(rows, 1):

        fps[q.get("fingerprint")] += 1
        templates[normalize(q["question_text"])] += 1

        domains[q["domain"]] += 1
        topics[(q["domain"], q["topic"])] += 1
        difficulties[q["difficulty"]] += 1

        if len(q.get("options", [])) != 4:
            errors.append((i, "options"))

        if q.get("correct_answer") not in q.get("options", []):
            errors.append((i, "correct_answer"))

        if not q.get("explanation"):
            errors.append((i, "explanation"))

        note = q.get("topic_note", {})

        if not note.get("summary"):
            errors.append((i, "topic_note.summary"))

        if not note.get("key_points"):
            errors.append((i, "topic_note.key_points"))

    duplicates = sum(v - 1 for v in fps.values() if v > 1)

    repeated_templates = {
        k: v for k, v in templates.items() if v > 1
    }

    print("=" * 70)
    print("GENERAL ACADEMIC MASTER QA")
    print("=" * 70)

    print(f"Total questions       : {len(rows)}")
    print(f"Unique fingerprints   : {len(fps)}")
    print(f"Duplicate questions   : {duplicates}")
    print(f"Unique templates      : {len(templates)}")
    print(f"Repeated templates    : {len(repeated_templates)}")
    print(
        f"Max template repeat   : "
        f"{max(templates.values()) if templates else 0}"
    )
    print(f"Validation errors     : {len(errors)}")

    print("\nDifficulty:")
    for k, v in difficulties.items():
        print(f"  {k}: {v}")

    print("\nDomains:")
    for k, v in domains.items():
        print(f"  {k}: {v}")

    print("\nTop repeated templates:")

    for template, count in templates.most_common(15):
        if count > 1:
            print(f"  {count}x | {template}")

    print("\nStatus:")

    if (
        len(rows) == 5000
        and len(fps) == 5000
        and duplicates == 0
        and not errors
    ):
        print("PASS")
    else:
        print("REVIEW")

    if errors:
        print("\nFirst errors:")
        for e in errors[:20]:
            print(e)


if __name__ == "__main__":
    main()
