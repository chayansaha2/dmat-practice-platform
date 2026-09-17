from __future__ import annotations

import random
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.auth import get_current_user
from app.core.supabase import supabase


router = APIRouter(
    prefix="/api/mocks",
    tags=["Mocks"],
)


# ============================================================
# CORE MOCK CONFIGURATION
# ============================================================

CORE_SECTIONS = [
    {
        "category": "figure_sequence",
        "count": 20,
        "duration_minutes": 25,
    },
    {
        "category": "mathematical_equation",
        "count": 20,
        "duration_minutes": 25,
    },
    {
        "category": "latin_square",
        "count": 20,
        "duration_minutes": 25,
    },
]

TOTAL_CORE_QUESTIONS = 60
TOTAL_CORE_DURATION = 75

VALID_DIFFICULTIES = {
    "easy",
    "medium",
    "hard",
}


class StartCoreMockRequest(BaseModel):
    difficulty: Optional[str] = Field(default=None)


# ============================================================
# SAFE QUESTION
# ============================================================

def safe_question(question: dict) -> dict:
    """
    Never expose the correct answer or solution to the browser.
    """

    return {
        "id": question["id"],
        "category": question["category"],
        "subtopic": question.get("subtopic"),
        "difficulty": question["difficulty"],
        "question_text": question.get("question_text"),
        "question_data": question.get("question_data"),
        "options": question.get("options"),
    }


# ============================================================
# DIFFICULTY DISTRIBUTION
# ============================================================

def get_difficulty_plan(
    count: int,
    difficulty: Optional[str],
) -> list[Optional[str]]:
    """
    If a difficulty is explicitly selected, all questions use it.

    For Mixed:
        approximately 1/3 Easy
        approximately 1/3 Medium
        approximately 1/3 Hard

    For 20 questions:
        7 Easy
        7 Medium
        6 Hard
    """

    if difficulty:
        if difficulty not in VALID_DIFFICULTIES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid difficulty: {difficulty}",
            )

        return [difficulty] * count

    base = count // 3
    remainder = count % 3

    easy_count = base
    medium_count = base
    hard_count = base

    if remainder >= 1:
        easy_count += 1

    if remainder >= 2:
        medium_count += 1

    plan = (
        ["easy"] * easy_count
        + ["medium"] * medium_count
        + ["hard"] * hard_count
    )

    random.shuffle(plan)

    return plan


# ============================================================
# FETCH QUESTIONS
# ============================================================

def fetch_questions_by_difficulty(
    category: str,
    difficulty: str,
    count: int,
) -> list[dict]:

    response = (
        supabase
        .table("questions")
        .select(
            "id,category,subtopic,difficulty,"
            "question_text,question_data,options"
        )
        .eq("category", category)
        .eq("difficulty", difficulty)
        .eq("validation_status", "verified")
        .eq("is_active", True)
        .limit(1000)
        .execute()
    )

    rows = response.data or []

    if len(rows) < count:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Not enough verified active questions for "
                f"{category}/{difficulty}. "
                f"Required={count}, available={len(rows)}"
            ),
        )

    return random.sample(rows, count)


def fetch_section_questions(
    category: str,
    count: int,
    difficulty: Optional[str] = None,
) -> list[dict]:
    """
    Select questions for one Core section.

    Guarantees:
    - correct category
    - verified
    - active
    - no duplicate question IDs
    - requested difficulty distribution
    """

    plan = get_difficulty_plan(
        count=count,
        difficulty=difficulty,
    )

    selected = []

    # Group requests by difficulty so we query each difficulty
    # only once.
    required_counts = {}

    for item in plan:
        required_counts[item] = (
            required_counts.get(item, 0) + 1
        )

    for requested_difficulty, requested_count in (
        required_counts.items()
    ):
        questions = fetch_questions_by_difficulty(
            category=category,
            difficulty=requested_difficulty,
            count=requested_count,
        )

        selected.extend(questions)

    # Safety check.
    ids = [question["id"] for question in selected]

    if len(ids) != len(set(ids)):
        raise HTTPException(
            status_code=500,
            detail=(
                f"Duplicate question detected while creating "
                f"{category} section."
            ),
        )

    random.shuffle(selected)

    return selected


# ============================================================
# CREATE CORE MOCK
# ============================================================

@router.post("/core/start")
def start_core_mock(
    request: StartCoreMockRequest,
    user=Depends(get_current_user),
):

    if (
        request.difficulty
        and request.difficulty not in VALID_DIFFICULTIES
    ):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid difficulty: {request.difficulty}",
        )

    selected_questions = []
    section_metadata = []

    question_order = 1

    # --------------------------------------------------------
    # Build all 3 sections
    # --------------------------------------------------------

    for section in CORE_SECTIONS:

        questions = fetch_section_questions(
            category=section["category"],
            count=section["count"],
            difficulty=request.difficulty,
        )

        section_start = question_order

        for question in questions:

            selected_questions.append(
                {
                    "question": question,
                    "question_order": question_order,
                    "category": section["category"],
                }
            )

            question_order += 1

        section_metadata.append(
            {
                "category": section["category"],
                "count": section["count"],
                "duration_minutes": section[
                    "duration_minutes"
                ],
                "start_order": section_start,
                "end_order": question_order - 1,
            }
        )

    # --------------------------------------------------------
    # Global safety checks
    # --------------------------------------------------------

    if len(selected_questions) != TOTAL_CORE_QUESTIONS:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Core mock generation failed. "
                f"Expected {TOTAL_CORE_QUESTIONS}, "
                f"got {len(selected_questions)}."
            ),
        )

    all_ids = [
        item["question"]["id"]
        for item in selected_questions
    ]

    if len(all_ids) != len(set(all_ids)):
        raise HTTPException(
            status_code=500,
            detail="Duplicate question detected in Core mock.",
        )

    # Verify exactly 20 per section.
    for section in CORE_SECTIONS:

        category_count = sum(
            1
            for item in selected_questions
            if item["category"] == section["category"]
        )

        if category_count != section["count"]:
            raise HTTPException(
                status_code=500,
                detail=(
                    f"Invalid section count for "
                    f"{section['category']}: "
                    f"{category_count}"
                ),
            )

    # --------------------------------------------------------
    # Create mock_tests row
    # --------------------------------------------------------

    mock_response = (
        supabase
        .table("mock_tests")
        .insert(
            {
                "title": "Core Mock Test",
                "description": (
                    "60-question dMAT Core practice mock "
                    "covering Figure Sequences, "
                    "Mathematical Equations and Latin Squares."
                ),
                "test_type": "core",
                "difficulty": request.difficulty,
                "duration_minutes": TOTAL_CORE_DURATION,
                "is_published": True,
            }
        )
        .execute()
    )

    if not mock_response.data:
        raise HTTPException(
            status_code=500,
            detail="Failed to create mock test.",
        )

    mock = mock_response.data[0]
    mock_id = mock["id"]

    # --------------------------------------------------------
    # Create mock_test_questions rows
    # --------------------------------------------------------

    rows = [
        {
            "mock_test_id": mock_id,
            "question_id": item["question"]["id"],
            "question_order": item["question_order"],
        }
        for item in selected_questions
    ]

    try:

        link_response = (
            supabase
            .table("mock_test_questions")
            .insert(rows)
            .execute()
        )

        if not link_response.data:
            raise RuntimeError(
                "No mock question rows were inserted."
            )

    except Exception as exc:

        try:
            (
                supabase
                .table("mock_tests")
                .delete()
                .eq("id", mock_id)
                .execute()
            )
        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail=f"Failed to create mock questions: {exc}",
        )

    # --------------------------------------------------------
    # Difficulty statistics
    # --------------------------------------------------------

    difficulty_counts = {
        "easy": 0,
        "medium": 0,
        "hard": 0,
    }

    for item in selected_questions:
        difficulty_counts[
            item["question"]["difficulty"]
        ] += 1

    # --------------------------------------------------------
    # Response
    # --------------------------------------------------------

    return {
        "mock_test": {
            "id": mock_id,
            "title": mock["title"],
            "test_type": mock["test_type"],
            "difficulty": mock["difficulty"],
            "duration_minutes": TOTAL_CORE_DURATION,
        },
        "total_questions": TOTAL_CORE_QUESTIONS,
        "total_duration_minutes": TOTAL_CORE_DURATION,
        "difficulty_distribution": difficulty_counts,
        "sections": section_metadata,
        "questions": [
            {
                "id": item["question"]["id"],
                "question_order": item["question_order"],
                "category": item["category"],
                "question": safe_question(
                    item["question"]
                ),
            }
            for item in selected_questions
        ],
    }


# ============================================================
# GET CORE MOCK
# ============================================================

@router.get("/{mock_id}")
def get_mock(
    mock_id: str,
    user=Depends(get_current_user),
):

    mock_response = (
        supabase
        .table("mock_tests")
        .select("*")
        .eq("id", mock_id)
        .eq("test_type", "core")
        .eq("is_published", True)
        .maybe_single()
        .execute()
    )

    if not mock_response.data:
        raise HTTPException(
            status_code=404,
            detail="Core mock test not found.",
        )

    mock = mock_response.data

    # --------------------------------------------------------
    # Get question mapping
    # --------------------------------------------------------

    question_response = (
        supabase
        .table("mock_test_questions")
        .select(
            "id,mock_test_id,question_id,question_order"
        )
        .eq("mock_test_id", mock_id)
        .order("question_order")
        .execute()
    )

    mappings = question_response.data or []

    if len(mappings) != TOTAL_CORE_QUESTIONS:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Invalid Core mock: expected "
                f"{TOTAL_CORE_QUESTIONS} questions, "
                f"found {len(mappings)}."
            ),
        )

    question_ids = [
        row["question_id"]
        for row in mappings
    ]

    # --------------------------------------------------------
    # Fetch safe question data only
    # --------------------------------------------------------

    questions_response = (
        supabase
        .table("questions")
        .select(
            "id,category,subtopic,difficulty,"
            "question_text,question_data,options"
        )
        .in_("id", question_ids)
        .eq("validation_status", "verified")
        .eq("is_active", True)
        .execute()
    )

    question_map = {
        row["id"]: row
        for row in (
            questions_response.data or []
        )
    }

    result = []

    for mapping in mappings:

        question = question_map.get(
            mapping["question_id"]
        )

        if not question:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Mock contains an unavailable "
                    "question."
                ),
            )

        result.append(
            {
                "id": question["id"],
                "question_order": mapping[
                    "question_order"
                ],
                "category": question["category"],
                "question": safe_question(
                    question
                ),
            }
        )

    return {
        "mock_test": mock,
        "total_questions": len(result),
        "total_duration_minutes": TOTAL_CORE_DURATION,
        "sections": CORE_SECTIONS,
        "questions": result,
    }


# ============================================================
# SUBMIT CORE MOCK
# ============================================================

class CoreMockAnswer(BaseModel):
    question_id: str
    selected_answer: Optional[str] = None
    time_spent_seconds: int = Field(default=0, ge=0)


class SubmitCoreMockRequest(BaseModel):
    answers: List[CoreMockAnswer] = Field(default_factory=list)
    total_time_seconds: int = Field(default=0, ge=0)


@router.post("/{mock_id}/submit")
def submit_core_mock(
    mock_id: str,
    request: SubmitCoreMockRequest,
    user=Depends(get_current_user),
):
    """
    Securely score a completed Core Mock.

    The client submits only question IDs and selected answers.
    Correct answers are fetched server-side and are never returned
    to the client.
    """

    user_id = user["id"]

    # --------------------------------------------------------
    # Validate mock
    # --------------------------------------------------------

    mock_response = (
        supabase
        .table("mock_tests")
        .select(
            "id,title,test_type,difficulty,duration_minutes,is_published"
        )
        .eq("id", mock_id)
        .eq("test_type", "core")
        .eq("is_published", True)
        .maybe_single()
        .execute()
    )

    if not mock_response.data:
        raise HTTPException(
            status_code=404,
            detail="Core mock test not found.",
        )

    mock = mock_response.data

    # --------------------------------------------------------
    # Fetch authoritative question mapping
    # --------------------------------------------------------

    mapping_response = (
        supabase
        .table("mock_test_questions")
        .select(
            "question_id,question_order"
        )
        .eq("mock_test_id", mock_id)
        .order("question_order")
        .execute()
    )

    mappings = mapping_response.data or []

    if len(mappings) != TOTAL_CORE_QUESTIONS:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Invalid Core mock: expected "
                f"{TOTAL_CORE_QUESTIONS} questions."
            ),
        )

    question_ids = [
        row["question_id"]
        for row in mappings
    ]

    if len(question_ids) != len(set(question_ids)):
        raise HTTPException(
            status_code=500,
            detail="Core mock contains duplicate questions.",
        )

    # --------------------------------------------------------
    # Normalize submitted answers
    # --------------------------------------------------------

    allowed_ids = set(question_ids)
    submitted = {}

    for answer in request.answers:
        question_id = answer.question_id

        if question_id not in allowed_ids:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Question {question_id} does not belong "
                    f"to this Core mock."
                ),
            )

        if question_id in submitted:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Duplicate answer submitted for "
                    f"question {question_id}."
                ),
            )

        selected = answer.selected_answer

        if selected is not None:
            selected = str(selected).strip().upper()

            if selected not in {"A", "B", "C", "D"}:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        f"Invalid answer '{selected}' "
                        f"for question {question_id}."
                    ),
                )

        submitted[question_id] = {
            "selected_answer": selected,
            "time_spent_seconds": answer.time_spent_seconds,
        }

    # --------------------------------------------------------
    # Fetch correct answers SERVER-SIDE
    # --------------------------------------------------------

    correct_response = (
        supabase
        .table("questions")
        .select(
            "id,category,correct_answer"
        )
        .in_("id", question_ids)
        .eq("validation_status", "verified")
        .eq("is_active", True)
        .execute()
    )

    correct_rows = correct_response.data or []

    if len(correct_rows) != TOTAL_CORE_QUESTIONS:
        raise HTTPException(
            status_code=500,
            detail="Unable to load the complete Core answer key.",
        )

    correct_map = {
        row["id"]: row["correct_answer"]
        for row in correct_rows
    }

    category_map = {
        row["id"]: row["category"]
        for row in correct_rows
    }

    # --------------------------------------------------------
    # Score
    # --------------------------------------------------------

    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0

    section_stats = {
        "figure_sequence": {
            "total": 0,
            "correct": 0,
            "incorrect": 0,
            "unanswered": 0,
        },
        "mathematical_equation": {
            "total": 0,
            "correct": 0,
            "incorrect": 0,
            "unanswered": 0,
        },
        "latin_square": {
            "total": 0,
            "correct": 0,
            "incorrect": 0,
            "unanswered": 0,
        },
    }

    question_attempt_rows = []

    for mapping in mappings:
        question_id = mapping["question_id"]
        category = category_map[question_id]

        stats = section_stats[category]
        stats["total"] += 1

        submitted_answer = submitted.get(
            question_id,
            {
                "selected_answer": None,
                "time_spent_seconds": 0,
            },
        )

        selected = (
            str(submitted_answer["selected_answer"]).strip().upper()
            if submitted_answer["selected_answer"] is not None
            else None
        )
        time_spent = submitted_answer["time_spent_seconds"]

        correct_answer = str(
            correct_map[question_id]
        ).strip().upper()

        if selected is None:
            is_correct = False
            unanswered_count += 1
            stats["unanswered"] += 1

        elif selected == correct_answer:
            is_correct = True
            correct_count += 1
            stats["correct"] += 1

        else:
            is_correct = False
            incorrect_count += 1
            stats["incorrect"] += 1

        question_attempt_rows.append(
            {
                "user_id": user_id,
                "attempt_id": None,
                "question_id": question_id,
                "selected_answer": selected,
                "is_correct": is_correct
                    if selected is not None
                    else None,
                "time_spent_seconds": time_spent,
            }
        )

    # --------------------------------------------------------
    # Calculate score
    # --------------------------------------------------------

    score = round(
        (correct_count / TOTAL_CORE_QUESTIONS) * 100,
        2,
    )

    total_time_seconds = max(
        0,
        request.total_time_seconds,
    )

    # --------------------------------------------------------
    # Create attempt
    # --------------------------------------------------------

    try:
        attempt_response = (
            supabase
            .table("mock_test_attempts")
            .insert(
                {
                    "user_id": user_id,
                    "mock_test_id": mock_id,
                    "score": score,
                    "total_questions": TOTAL_CORE_QUESTIONS,
                    "correct_answers": correct_count,
                    "incorrect_answers": incorrect_count,
                    "unanswered_answers": unanswered_count,
                    "total_time_seconds": total_time_seconds,
                    "status": "completed",
                }
            )
            .execute()
        )

        if not attempt_response.data:
            raise RuntimeError(
                "Supabase returned no attempt row."
            )

    except Exception as exc:
        print(
            "CORE MOCK ATTEMPT INSERT ERROR:",
            repr(exc),
            flush=True,
        )

        raise HTTPException(
            status_code=500,
            detail=f"Failed to save mock attempt: {exc}",
        )

    attempt = attempt_response.data[0]
    attempt_id = attempt["id"]

    # --------------------------------------------------------
    # Attach attempt ID and save question attempts
    # --------------------------------------------------------

    for row in question_attempt_rows:
        row["attempt_id"] = attempt_id

    try:
        question_attempt_response = (
            supabase
            .table("question_attempts")
            .insert(question_attempt_rows)
            .execute()
        )

        if len(
            question_attempt_response.data or []
        ) != TOTAL_CORE_QUESTIONS:
            raise RuntimeError(
                "Not all question attempts were saved."
            )

    except Exception as exc:
        # Keep the database from retaining a completed attempt
        # without its question-level records.
        try:
            (
                supabase
                .table("mock_test_attempts")
                .delete()
                .eq("id", attempt_id)
                .eq("user_id", user_id)
                .execute()
            )
        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail=f"Failed to save question attempts: {exc}",
        )

    # --------------------------------------------------------
    # Section accuracy
    # --------------------------------------------------------

    for stats in section_stats.values():
        total = stats["total"]

        stats["accuracy"] = (
            round(
                (stats["correct"] / total) * 100,
                2,
            )
            if total
            else 0
        )

    # --------------------------------------------------------
    # Safe response
    # --------------------------------------------------------

    return {
        "attempt": {
            "id": attempt_id,
            "mock_test_id": mock_id,
            "status": "completed",
            "completed_at": attempt.get("completed_at"),
        },
        "result": {
            "score": score,
            "total_questions": TOTAL_CORE_QUESTIONS,
            "correct_answers": correct_count,
            "incorrect_answers": incorrect_count,
            "unanswered_answers": unanswered_count,
            "accuracy": score,
            "total_time_seconds": total_time_seconds,
        },
        "sections": section_stats,
    }
