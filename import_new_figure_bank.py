import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SECRET_KEY"]

BANK = Path(
    "question_factory/figure_sequences/dmat_style/"
    "figure_sequence_production_5000.jsonl"
)

REST = f"{SUPABASE_URL}/rest/v1/questions"

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=minimal",
}

print("=" * 70)
print("IMPORTING NEW FIGURE SEQUENCE PRODUCTION BANK")
print("=" * 70)

questions = []

with BANK.open("r", encoding="utf-8") as f:
    for line in f:
        q = json.loads(line)

        questions.append({
            "category": "figure_sequence",
            "subtopic": "figure_sequences",
            "difficulty": q["difficulty"],
            "question_text": q["question_text"],

            # Student-visible data
            "question_data": {
                "matrix_size": q["matrix_size"],
                "observed_matrices": q["observed_matrices"],
            },

            "options": q["options"],

            # Protected answer
            "correct_answer": q["correct_answer"],

            # Protected future matrices
            "answer_data": {
                "future_matrices": q["future_matrices"],
            },

            "explanation": None,

            # Protected solution/debug information
            "solution_data": {
                "rules": q["rules"],
                "sequence_figures": q["sequence_figures"],
                "figure_count": q["figure_count"],
            },

            "fingerprint": q["fingerprint"],
            "validation_status": "verified",
            "source_type": "original",
            "is_active": True,
        })

print(f"\nLoaded: {len(questions)}")

if len(questions) != 5000:
    raise RuntimeError("Production bank is not exactly 5000 questions.")

# Check duplicate fingerprints before touching DB
fingerprints = [q["fingerprint"] for q in questions]

if len(set(fingerprints)) != 5000:
    raise RuntimeError("Duplicate fingerprints detected.")

print("Fingerprint check: PASS")

# Import in batches
batch_size = 100
inserted = 0

print("\nStarting import...")

for start in range(0, len(questions), batch_size):
    batch = questions[start:start + batch_size]

    response = requests.post(
        REST,
        headers=HEADERS,
        json=batch,
        timeout=120,
    )

    if response.status_code not in (200, 201):
        print("\nIMPORT FAILED")
        print("HTTP:", response.status_code)
        print(response.text[:5000])
        raise RuntimeError("Import failed.")

    inserted += len(batch)

    if inserted % 500 == 0 or inserted == 5000:
        print(f"  Imported: {inserted}/5000")

print("\nImport complete.")

# ---------------------------------------------------------
# VERIFY
# ---------------------------------------------------------

def count_questions(category, active=None):
    params = {
        "select": "id",
        "category": f"eq.{category}",
        "limit": 1,
    }

    if active is not None:
        params["is_active"] = f"eq.{str(active).lower()}"

    response = requests.get(
        REST,
        headers={
            **HEADERS,
            "Prefer": "count=exact",
        },
        params=params,
        timeout=60,
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Count failed: {response.status_code}\n{response.text}"
        )

    content_range = response.headers.get("Content-Range", "")

    if "/" in content_range:
        return int(content_range.split("/")[-1])

    return len(response.json())


print("\n" + "=" * 70)
print("FINAL DATABASE VERIFICATION")
print("=" * 70)

figure_total = count_questions("figure_sequence")
figure_active = count_questions("figure_sequence", True)
figure_inactive = count_questions("figure_sequence", False)

math_total = count_questions("mathematical_equation")
latin_total = count_questions("latin_square")
academic_total = count_questions("general_academic")

print(f"Figure Sequence total:    {figure_total}")
print(f"Figure Sequence active:   {figure_active}")
print(f"Figure Sequence inactive: {figure_inactive}")
print(f"Mathematical Equation:     {math_total}")
print(f"Latin Square:              {latin_total}")
print(f"General Academic:          {academic_total}")

expected = (
    figure_total == 5063
    and figure_active == 5000
    and figure_inactive == 63
    and math_total == 5000
    and latin_total == 5000
    and academic_total == 5000
)

print("\n" + "=" * 70)

if expected:
    print("STATUS: PASS")
    print("ACTIVE PRODUCTION BANK: 5000")
    print("TOTAL DATABASE QUESTIONS: 20063")
else:
    print("STATUS: FAIL")
    raise SystemExit(1)

print("=" * 70)
