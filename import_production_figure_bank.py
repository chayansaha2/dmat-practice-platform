import os
import json
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SECRET_KEY"]

BANK = Path(
    "question_factory/figure_sequences/dmat_style/"
    "figure_sequence_production_5000.jsonl"
)

BACKUP = Path(
    "question_factory/figure_sequences/dmat_style/"
    "figure_sequence_old_backup.jsonl"
)

REST = f"{SUPABASE_URL}/rest/v1/questions"

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
}

print("=" * 70)
print("FIGURE SEQUENCE PRODUCTION IMPORT")
print("=" * 70)

# ---------------------------------------------------------
# 1. Check production bank
# ---------------------------------------------------------
if not BANK.exists():
    raise FileNotFoundError(f"Production bank not found: {BANK}")

print("\n[1/6] Loading production bank...")

questions = []

with BANK.open("r", encoding="utf-8") as f:
    for line in f:
        q = json.loads(line)

        # Only verified production questions
        row = {
            "category": "figure_sequence",
            "subtopic": "figure_sequences",
            "difficulty": q["difficulty"],
            "question_text": q["question_text"],

            # IMPORTANT:
            # Do NOT put future_matrices here.
            # This is exposed to the active frontend.
            "question_data": {
                "matrix_size": q["matrix_size"],
                "observed_matrices": q["observed_matrices"],
            },

            "options": q["options"],

            "correct_answer": q["correct_answer"],

            # Hidden from active-question API
            "answer_data": {
                "future_matrices": q["future_matrices"],
            },

            "explanation": None,

            # Hidden solution information
            "solution_data": {
                "rules": q["rules"],
                "sequence_figures": q["sequence_figures"],
                "figure_count": q["figure_count"],
            },

            "fingerprint": q["fingerprint"],
            "validation_status": "verified",
            "source_type": "original",
        }

        questions.append(row)

print(f"Production questions loaded: {len(questions)}")

if len(questions) != 5000:
    raise RuntimeError(
        f"Expected 5000 production questions, got {len(questions)}"
    )

# ---------------------------------------------------------
# 2. Backup current Figure Sequence bank
# ---------------------------------------------------------
print("\n[2/6] Backing up current Figure Sequence bank...")

backup_rows = []
offset = 0
page_size = 1000

while True:
    params = {
        "select": "*",
        "category": "eq.figure_sequence",
        "order": "id",
        "limit": page_size,
        "offset": offset,
    }

    r = requests.get(
        REST,
        headers=HEADERS,
        params=params,
        timeout=60,
    )

    if r.status_code != 200:
        raise RuntimeError(
            f"Backup SELECT failed: {r.status_code}\n{r.text}"
        )

    page = r.json()

    if not page:
        break

    backup_rows.extend(page)
    print(f"  Backed up: {len(backup_rows)}")

    if len(page) < page_size:
        break

    offset += page_size

BACKUP.parent.mkdir(parents=True, exist_ok=True)

with BACKUP.open("w", encoding="utf-8") as f:
    for row in backup_rows:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

print(f"Backup saved: {BACKUP}")
print(f"Old Figure Sequence questions: {len(backup_rows)}")

if len(backup_rows) == 0:
    raise RuntimeError(
        "No existing Figure Sequence questions found. "
        "Stopping to avoid accidental import."
    )

# ---------------------------------------------------------
# 3. Delete ONLY figure_sequence
# ---------------------------------------------------------
print("\n[3/6] Deleting OLD Figure Sequence questions...")

r = requests.delete(
    REST,
    headers={
        **HEADERS,
        "Prefer": "return=minimal",
    },
    params={
        "category": "eq.figure_sequence",
    },
    timeout=120,
)

if r.status_code not in (200, 204):
    raise RuntimeError(
        f"DELETE failed: {r.status_code}\n{r.text}"
    )

print("Old Figure Sequence bank deleted.")

# ---------------------------------------------------------
# 4. Insert production bank
# ---------------------------------------------------------
print("\n[4/6] Importing NEW production bank...")

batch_size = 100
inserted = 0

for start in range(0, len(questions), batch_size):
    batch = questions[start:start + batch_size]

    r = requests.post(
        REST,
        headers={
            **HEADERS,
            "Prefer": "return=minimal",
        },
        json=batch,
        timeout=120,
    )

    if r.status_code not in (200, 201):
        print("\nIMPORT FAILED.")
        print(f"HTTP: {r.status_code}")
        print(r.text[:3000])
        print("\nBackup is available at:")
        print(BACKUP)
        raise RuntimeError("Production import failed.")

    inserted += len(batch)

    if inserted % 500 == 0 or inserted == len(questions):
        print(f"  Imported: {inserted}/5000")

    time.sleep(0.05)

print("New Figure Sequence bank imported.")

# ---------------------------------------------------------
# 5. Verify Figure Sequence count
# ---------------------------------------------------------
print("\n[5/6] Verifying database...")

def get_count(category):
    r = requests.get(
        REST,
        headers={
            **HEADERS,
            "Prefer": "count=exact",
        },
        params={
            "select": "id",
            "category": f"eq.{category}",
            "limit": 1,
        },
        timeout=60,
    )

    if r.status_code != 200:
        raise RuntimeError(
            f"Count failed for {category}: "
            f"{r.status_code}\n{r.text}"
        )

    content_range = r.headers.get("Content-Range", "")

    if "/" in content_range:
        return int(content_range.split("/")[-1])

    return len(r.json())


counts = {
    "figure_sequence": get_count("figure_sequence"),
    "mathematical_equation": get_count("mathematical_equation"),
    "latin_square": get_count("latin_square"),
    "general_academic": get_count("general_academic"),
}

for category, count in counts.items():
    print(f"  {category}: {count}")

# ---------------------------------------------------------
# 6. Final verification
# ---------------------------------------------------------
print("\n[6/6] FINAL DATABASE QA")

expected = {
    "figure_sequence": 5000,
    "mathematical_equation": 5000,
    "latin_square": 5000,
    "general_academic": 5000,
}

passed = counts == expected

print("\nExpected:")
for k, v in expected.items():
    print(f"  {k}: {v}")

print("\nActual:")
for k, v in counts.items():
    print(f"  {k}: {v}")

print("\n" + "=" * 70)

if passed:
    print("STATUS: PASS")
    print("=" * 70)
    print("\nTOTAL QUESTIONS:", sum(counts.values()))
    print("Figure Sequence production bank is now LIVE.")
else:
    print("STATUS: FAIL")
    print("=" * 70)
    raise SystemExit(1)
