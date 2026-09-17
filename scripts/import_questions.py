import json
import os
import sys
from pathlib import Path
from copy import deepcopy

from dotenv import load_dotenv
from supabase import create_client


# ============================================================
# CONFIG
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY")

if not SUPABASE_URL or not SUPABASE_SECRET_KEY:
    print("ERROR: Missing SUPABASE_URL or SUPABASE_SECRET_KEY")
    sys.exit(1)


BATCH_SIZE = 250


BANKS = {
    "figure_sequence":
        ROOT / "question_factory/figure_sequences/data/figure_sequence_bank.jsonl",

    "mathematical_equation":
        ROOT / "question_factory/mathematical_equations/data/mathematical_equation_bank.jsonl",

    "latin_square":
        ROOT / "question_factory/latin_squares/data/latin_square_bank.jsonl",

    "general_academic":
        ROOT / "question_factory/general_academic/data/general_academic_bank.jsonl",
}


# ============================================================
# SUPABASE
# ============================================================

print("=" * 70)
print("dMAT QUESTION BANK IMPORTER")
print("=" * 70)

print("\nConnecting to Supabase...")

try:
    supabase = create_client(
        SUPABASE_URL,
        SUPABASE_SECRET_KEY
    )
    print("Connection: OK")
except Exception as e:
    print("ERROR connecting to Supabase:")
    print(e)
    sys.exit(1)


# ============================================================
# JSONL READER
# ============================================================

def read_jsonl(path):
    records = []

    with open(path, "r", encoding="utf-8") as f:
        for line_number, line in enumerate(f, 1):

            line = line.strip()

            if not line:
                continue

            try:
                records.append(json.loads(line))
            except Exception as e:
                print(
                    f"[JSON ERROR] {path.name} "
                    f"line {line_number}: {e}"
                )

    return records


# ============================================================
# SAFE JSON COPY
# ============================================================

def safe_copy(value):
    """
    Creates a completely independent JSON-compatible object.

    This prevents circular-reference problems.
    """
    if value is None:
        return None

    return json.loads(
        json.dumps(
            value,
            ensure_ascii=False
        )
    )


# ============================================================
# FIGURE SEQUENCE
# ============================================================

def map_figure_sequence(q):

    return {
        "category": "figure_sequence",

        "subtopic": q.get("pattern_family"),

        "difficulty": q.get("difficulty"),

        "question_text": q.get("question_text"),

        "question_data": safe_copy({
            "sequence": q.get("sequence"),
            "sequence_figures": q.get("sequence_figures"),
            "pattern_family": q.get("pattern_family"),
            "pattern_signature": q.get("pattern_signature"),
            "rule_signature": q.get("rule_signature"),
            "rule_family_signature": q.get(
                "rule_family_signature"
            )
        }),

        "options": safe_copy(
            q.get("options")
        ),

        "correct_answer": q.get(
            "correct_answer"
        ),

        "answer_data": safe_copy({
            "answer_figure": q.get(
                "answer_figure"
            )
        }),

        "explanation": None,

        "solution_data": safe_copy({
            "rule_signature": q.get(
                "rule_signature"
            ),
            "rule_family_signature": q.get(
                "rule_family_signature"
            )
        }),

        "fingerprint": (
            q.get("exact_fingerprint")
            or q.get("fingerprint")
            or q.get("structural_fingerprint")
        ),

        "validation_status": q.get(
            "validation_status",
            "pending"
        ),

        "source_type": q.get(
            "source_type",
            "original"
        )
    }


# ============================================================
# MATHEMATICAL EQUATION
# ============================================================

def map_mathematical_equation(q):

    return {
        "category": "mathematical_equation",

        "subtopic": "systems_of_equations",

        "difficulty": q.get("difficulty"),

        "question_text": q.get(
            "question_text"
        ),

        "question_data": safe_copy({
            "equations": q.get(
                "equations"
            ),
            "variables": q.get(
                "variables"
            ),
            "coefficients": q.get(
                "coefficients"
            )
        }),

        "options": safe_copy(
            q.get("options")
        ),

        "correct_answer": q.get(
            "correct_answer"
        ),

        "answer_data": safe_copy({
            "solution": q.get(
                "solution"
            )
        }),

        "explanation": q.get(
            "explanation"
        ),

        "solution_data": safe_copy({
            "solution": q.get(
                "solution"
            ),
            "variables": q.get(
                "variables"
            ),
            "coefficients": q.get(
                "coefficients"
            )
        }),

        "fingerprint": q.get(
            "fingerprint"
        ),

        "validation_status": q.get(
            "validation_status",
            "pending"
        ),

        "source_type": q.get(
            "source_type",
            "original"
        )
    }


# ============================================================
# LATIN SQUARE
# ============================================================

def map_latin_square(q):

    size = q.get("size")

    return {
        "category": "latin_square",

        "subtopic": (
            f"latin_square_{size}x{size}"
        ),

        "difficulty": q.get(
            "difficulty"
        ),

        "question_text": q.get(
            "question_text"
        ),

        "question_data": safe_copy({
            "size": q.get("size"),
            "grid": q.get("grid"),
            "solution_grid": q.get(
                "solution_grid"
            ),
            "missing_positions": q.get(
                "missing_positions"
            ),
            "correct_answers": q.get(
                "correct_answers"
            ),
            "solution_count": q.get(
                "solution_count"
            )
        }),

        # IMPORTANT:
        # Latin Square options are a DICT.
        "options": safe_copy(
            q.get("options")
        ),

        # Actual bank uses correct_options.
        "correct_answer": q.get(
            "correct_options"
        ),

        "answer_data": safe_copy({
            "correct_answers": q.get(
                "correct_answers"
            ),
            "correct_options": q.get(
                "correct_options"
            )
        }),

        "explanation": None,

        "solution_data": safe_copy({
            "solution_grid": q.get(
                "solution_grid"
            ),
            "missing_positions": q.get(
                "missing_positions"
            )
        }),

        "fingerprint": (
            q.get("fingerprint")
            or q.get("answer_fingerprint")
            or q.get("structural_fingerprint")
        ),

        "validation_status": q.get(
            "validation_status",
            "pending"
        ),

        "source_type": q.get(
            "source_type",
            "original"
        )
    }


# ============================================================
# GENERAL ACADEMIC
# ============================================================

def map_general_academic(q):

    original_question_data = q.get(
        "question_data"
    )

    if not isinstance(
        original_question_data,
        dict
    ):
        original_question_data = {}

    # IMPORTANT:
    # We copy only primitive/useful fields.
    # We NEVER put the original q inside question_data.
    return {
        "category": "general_academic",

        "subtopic": (
            f"{q.get('domain')} / "
            f"{q.get('topic')} / "
            f"{q.get('subtopic')}"
        ),

        "difficulty": q.get(
            "difficulty"
        ),

        "question_text": q.get(
            "question_text"
        ),

        "question_data": safe_copy({
            "domain": q.get("domain"),
            "topic": q.get("topic"),
            "subtopic": q.get("subtopic"),
            "topic_note": q.get(
                "topic_note"
            ),
            "generator": original_question_data.get(
                "generator"
            ),
            "original": original_question_data.get(
                "original",
                True
            )
        }),

        # General Academic options are a LIST.
        "options": safe_copy(
            q.get("options")
        ),

        "correct_answer": q.get(
            "correct_answer"
        ),

        "answer_data": safe_copy({
            "correct_answer": q.get(
                "correct_answer"
            )
        }),

        "explanation": q.get(
            "explanation"
        ),

        "solution_data": safe_copy({
            "topic_note": q.get(
                "topic_note"
            )
        }),

        "fingerprint": q.get(
            "fingerprint"
        ),

        "validation_status": "verified",

        "source_type": "original"
    }


# ============================================================
# MAPPERS
# ============================================================

MAPPERS = {
    "figure_sequence": map_figure_sequence,
    "mathematical_equation": map_mathematical_equation,
    "latin_square": map_latin_square,
    "general_academic": map_general_academic
}


# ============================================================
# VALIDATION
# ============================================================

def validate_row(row, category, number):

    errors = []

    # --------------------------------------------------------
    # STRICT LATIN SQUARE OPTION VALIDATION
    # --------------------------------------------------------
    # Never allow an answer label whose option does not contain
    # the generator's actual correct answer.
    if category == "latin_square":

        options = row.get("options")
        correct_option = row.get("correct_answer")
        answer_data = row.get("answer_data") or {}
        correct_answers = answer_data.get("correct_answers")

        if not isinstance(options, dict):
            errors.append("latin_options_not_dict")

        elif set(options.keys()) != {"A", "B", "C", "D"}:
            errors.append("latin_options_labels")

        elif not correct_option:
            errors.append("latin_correct_option_missing")

        elif correct_option not in options:
            errors.append("latin_correct_option_not_in_options")

        elif not isinstance(correct_answers, list) or not correct_answers:
            errors.append("latin_correct_answers_missing")

        else:
            expected = "|".join(
                str(value).strip()
                for value in correct_answers
            )

            actual = str(
                options.get(correct_option, "")
            ).strip()

            if actual != expected:
                errors.append(
                    "latin_correct_option_value_mismatch"
                )

            if len(set(options.values())) != 4:
                errors.append(
                    "latin_duplicate_option_values"
                )

    if row["category"] != category:
        errors.append("category")

    if row.get("difficulty") not in {
        "easy",
        "medium",
        "hard"
    }:
        errors.append("difficulty")

    if not row.get("question_text"):
        errors.append("question_text")

    if row.get("options") is None:
        errors.append("options")

    if not row.get("correct_answer"):
        errors.append("correct_answer")

    if not row.get("fingerprint"):
        errors.append("fingerprint")

    if row.get("validation_status") != "verified":
        errors.append(
            f"validation_status={row.get('validation_status')}"
        )

    if errors:
        print(
            f"[INVALID] {category} #{number}: "
            + ", ".join(errors)
        )
        return False

    return True


# ============================================================
# LOAD + MAP ALL QUESTIONS
# ============================================================

all_rows = []

print("\n")
print("=" * 70)
print("LOADING BANKS")
print("=" * 70)

for category, path in BANKS.items():

    print("\n" + "-" * 70)
    print(category)
    print("-" * 70)

    print("File:", path)

    if not path.exists():
        print("ERROR: Bank file missing!")
        sys.exit(1)

    records = read_jsonl(path)

    print(
        "Local questions:",
        len(records)
    )

    mapper = MAPPERS[category]

    valid = 0
    invalid = 0

    for number, q in enumerate(
        records,
        start=1
    ):

        try:

            row = mapper(q)

            if validate_row(
                row,
                category,
                number
            ):

                all_rows.append(row)
                valid += 1

            else:
                invalid += 1

        except Exception as e:

            invalid += 1

            print(
                f"[ERROR] {category} #{number}: {e}"
            )

    print(
        "Valid:",
        valid
    )

    print(
        "Invalid:",
        invalid
    )


# ============================================================
# LATIN SAFETY CHECK
# ============================================================

latin_rows = [
    row for row in all_rows
    if row.get("category") == "latin_square"
]

latin_invalid = []

for number, row in enumerate(latin_rows, start=1):

    options = row.get("options") or {}
    correct_option = row.get("correct_answer")
    answer_data = row.get("answer_data") or {}
    correct_answers = answer_data.get("correct_answers") or []

    expected = "|".join(
        str(value).strip()
        for value in correct_answers
    )

    actual = str(
        options.get(correct_option, "")
    ).strip()

    if (
        set(options.keys()) != {"A", "B", "C", "D"}
        or correct_option not in options
        or actual != expected
        or len(set(options.values())) != 4
    ):
        latin_invalid.append(number)

print("\n")
print("=" * 70)
print("LATIN PRODUCTION IMPORT SAFETY CHECK")
print("=" * 70)
print("Latin rows:", len(latin_rows))
print("Invalid Latin rows:", len(latin_invalid))

if latin_invalid:
    print(
        "First invalid rows:",
        latin_invalid[:10]
    )
    print(
        "IMPORT ABORTED: invalid Latin question detected."
    )
    sys.exit(1)

print("Latin safety check: PASS")


# ============================================================
# LOCAL DUPLICATE CHECK
# ============================================================

print("\n")
print("=" * 70)
print("LOCAL DUPLICATE CHECK")
print("=" * 70)

seen = set()
unique_rows = []
duplicates = 0

for row in all_rows:

    fp = row["fingerprint"]

    if fp in seen:
        duplicates += 1
        continue

    seen.add(fp)
    unique_rows.append(row)


print(
    "Loaded:",
    len(all_rows)
)

print(
    "Unique:",
    len(unique_rows)
)

print(
    "Duplicates:",
    duplicates
)


# ============================================================
# EXISTING SUPABASE FINGERPRINTS
# ============================================================

print("\n")
print("=" * 70)
print("CHECKING SUPABASE")
print("=" * 70)

existing = set()

try:

    response = (
        supabase
        .table("questions")
        .select("fingerprint")
        .execute()
    )

    for item in response.data or []:

        fp = item.get(
            "fingerprint"
        )

        if fp:
            existing.add(fp)

    print(
        "Existing questions:",
        len(existing)
    )

except Exception as e:

    print(
        "ERROR reading Supabase:"
    )
    print(e)
    sys.exit(1)


# ============================================================
# FILTER NEW
# ============================================================

new_rows = [
    row
    for row in unique_rows
    if row["fingerprint"] not in existing
]

print(
    "New questions:",
    len(new_rows)
)

print(
    "Skipped existing:",
    len(unique_rows) - len(new_rows)
)


if not new_rows:

    print("\nNothing new to import.")
    print("=" * 70)
    sys.exit(0)


# ============================================================
# FINAL JSON SERIALIZATION TEST
# ============================================================

print("\n")
print("=" * 70)
print("JSON SERIALIZATION TEST")
print("=" * 70)

try:

    # Test the complete payload BEFORE sending it.
    json.dumps(
        new_rows,
        ensure_ascii=False
    )

    print(
        "Serialization: PASS"
    )

except Exception as e:

    print(
        "Serialization: FAILED"
    )

    print(e)

    sys.exit(1)


# ============================================================
# INSERT
# ============================================================

print("\n")
print("=" * 70)
print("INSERTING")
print("=" * 70)

inserted = 0
failed = 0

for start in range(
    0,
    len(new_rows),
    BATCH_SIZE
):

    batch = new_rows[
        start:start + BATCH_SIZE
    ]

    batch_number = (
        start // BATCH_SIZE
    ) + 1

    total_batches = (
        len(new_rows) + BATCH_SIZE - 1
    ) // BATCH_SIZE

    print(
        f"\nBatch "
        f"{batch_number}/{total_batches} "
        f"({len(batch)} questions)"
    )

    try:

        response = (
            supabase
            .table("questions")
            .insert(batch)
            .execute()
        )

        count = len(
            response.data or batch
        )

        inserted += count

        print(
            "SUCCESS:",
            count,
            "inserted"
        )

    except Exception as e:

        print(
            "BATCH FAILED:"
        )

        print(e)

        print(
            "Trying individual questions..."
        )

        for row in batch:

            try:

                (
                    supabase
                    .table("questions")
                    .insert(row)
                    .execute()
                )

                inserted += 1

            except Exception as individual_error:

                failed += 1

                print(
                    "[FAILED QUESTION]",
                    row.get("fingerprint")
                )

                print(
                    individual_error
                )


# ============================================================
# FINAL RESULT
# ============================================================

print("\n")
print("=" * 70)
print("IMPORT COMPLETE")
print("=" * 70)

print(
    "Inserted:",
    inserted
)

print(
    "Failed:",
    failed
)

print(
    "Total processed:",
    len(new_rows)
)

print("=" * 70)

if failed == 0:
    print("STATUS: SUCCESS")
else:
    print("STATUS: COMPLETED WITH ERRORS")

print("=" * 70)
