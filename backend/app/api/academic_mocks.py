from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.auth import get_current_user
from app.core.supabase import supabase


router = APIRouter(
    prefix="/api/academic-mock",
    tags=["General Academic Mock"],
)

CATEGORY = "general_academic"
TOTAL_QUESTIONS = 60
DURATION_MINUTES = 90

VALID_DIFFICULTIES = {
    "easy",
    "medium",
    "hard",
}


class StartAcademicMockRequest(BaseModel):
    difficulty: Optional[str] = Field(default=None)


class AcademicAnswer(BaseModel):
    question_id: str
    selected_answer: Optional[str] = None
    time_spent_seconds: int = Field(default=0, ge=0)


class SubmitAcademicMockRequest(BaseModel):
    mock_id: str
    answers: List[AcademicAnswer] = Field(default_factory=list)
    total_time_seconds: int = Field(default=0, ge=0)


def safe_question(question: dict) -> dict:
    """
    Never expose correct_answer, explanation or solution_data.
    """

    return {
        "id": question["id"],
        "category": question["category"],
        "subtopic": question.get("subtopic"),
        "difficulty": question.get("difficulty"),
        "question_text": question.get("question_text"),
        "question_data": question.get("question_data"),
        "options": question.get("options"),
    }


def get_difficulty_plan(
    difficulty: Optional[str],
) -> List[str]:

    if difficulty:
        if difficulty not in VALID_DIFFICULTIES:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid difficulty: {difficulty}",
            )

        return [difficulty] * TOTAL_QUESTIONS

    base = TOTAL_QUESTIONS // 3
    remainder = TOTAL_QUESTIONS % 3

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


def fetch_questions(
    difficulty: Optional[str],
) -> list[dict]:

    plan = get_difficulty_plan(difficulty)

    required = {}

    for item in plan:
        required[item] = required.get(item, 0) + 1

    selected = []

    for requested_difficulty, count in required.items():

        response = (
            supabase
            .table("questions")
            .select(
                "id,category,subtopic,difficulty,"
                "question_text,question_data,options"
            )
            .eq("category", CATEGORY)
            .eq("difficulty", requested_difficulty)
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
                    f"Not enough verified General Academic "
                    f"questions for difficulty "
                    f"{requested_difficulty}. "
                    f"Required={count}, available={len(rows)}"
                ),
            )

        selected.extend(random.sample(rows, count))

    ids = [q["id"] for q in selected]

    if len(ids) != len(set(ids)):
        raise HTTPException(
            status_code=500,
            detail="Duplicate question detected.",
        )

    random.shuffle(selected)

    return selected


@router.post("/start")
def start_academic_mock(
    request: StartAcademicMockRequest,
    user=Depends(get_current_user),
):

    questions = fetch_questions(request.difficulty)

    mock_response = (
        supabase
        .table("mock_tests")
        .insert(
            {
                "title": "General Academic Mock",
                "description": (
                    "90-minute General Academic "
                    "practice mock."
                ),
                "test_type": "general_academic",
                "difficulty": request.difficulty,
                "duration_minutes": DURATION_MINUTES,
                "is_published": True,
            }
        )
        .execute()
    )

    if not mock_response.data:
        raise HTTPException(
            status_code=500,
            detail="Failed to create General Academic mock.",
        )

    mock = mock_response.data[0]
    mock_id = mock["id"]

    mapping_rows = [
        {
            "mock_test_id": mock_id,
            "question_id": question["id"],
            "question_order": index + 1,
        }
        for index, question in enumerate(questions)
    ]

    try:

        mapping_response = (
            supabase
            .table("mock_test_questions")
            .insert(mapping_rows)
            .execute()
        )

        if len(mapping_response.data or []) != TOTAL_QUESTIONS:
            raise RuntimeError(
                "Not all mock questions were created."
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

    difficulty_counts = {
        "easy": 0,
        "medium": 0,
        "hard": 0,
    }

    for question in questions:
        difficulty_counts[
            question["difficulty"]
        ] += 1

    return {
        "mock_test": {
            "id": mock_id,
            "title": mock["title"],
            "description": mock.get("description"),
            "test_type": mock["test_type"],
            "difficulty": mock.get("difficulty"),
            "duration_minutes": DURATION_MINUTES,
        },
        "total_questions": TOTAL_QUESTIONS,
        "total_duration_minutes": DURATION_MINUTES,
        "difficulty_distribution": difficulty_counts,
        "questions": [
            {
                "id": question["id"],
                "question_order": index + 1,
                "question": safe_question(question),
            }
            for index, question in enumerate(questions)
        ],
    }


@router.get("/{mock_id}")
def get_academic_mock(
    mock_id: str,
    user=Depends(get_current_user),
):

    mock_response = (
        supabase
        .table("mock_tests")
        .select("*")
        .eq("id", mock_id)
        .eq("test_type", "general_academic")
        .eq("is_published", True)
        .maybe_single()
        .execute()
    )

    if not mock_response.data:
        raise HTTPException(
            status_code=404,
            detail="General Academic mock not found.",
        )

    mock = mock_response.data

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

    if len(mappings) != TOTAL_QUESTIONS:
        raise HTTPException(
            status_code=500,
            detail=(
                f"Invalid General Academic mock. "
                f"Expected {TOTAL_QUESTIONS}, "
                f"found {len(mappings)}."
            ),
        )

    question_ids = [
        row["question_id"]
        for row in mappings
    ]

    questions_response = (
        supabase
        .table("questions")
        .select(
            "id,category,subtopic,difficulty,"
            "question_text,question_data,options"
        )
        .in_("id", question_ids)
        .eq("category", CATEGORY)
        .eq("validation_status", "verified")
        .eq("is_active", True)
        .execute()
    )

    question_map = {
        row["id"]: row
        for row in (questions_response.data or [])
    }

    result = []

    for mapping in mappings:

        question = question_map.get(
            mapping["question_id"]
        )

        if not question:
            raise HTTPException(
                status_code=500,
                detail="Mock contains an unavailable question.",
            )

        result.append(
            {
                "id": question["id"],
                "question_order": mapping["question_order"],
                "question": safe_question(question),
            }
        )

    return {
        "mock_test": {
            "id": mock["id"],
            "title": mock["title"],
            "description": mock.get("description"),
            "test_type": mock["test_type"],
            "difficulty": mock.get("difficulty"),
            "duration_minutes": DURATION_MINUTES,
        },
        "total_questions": len(result),
        "total_duration_minutes": DURATION_MINUTES,
        "questions": result,
    }


@router.post("/submit")
def submit_academic_mock(
    request: SubmitAcademicMockRequest,
    user=Depends(get_current_user),
):

    user_id = user["id"]

    mock_response = (
        supabase
        .table("mock_tests")
        .select("*")
        .eq("id", request.mock_id)
        .eq("test_type", "general_academic")
        .eq("is_published", True)
        .maybe_single()
        .execute()
    )

    if not mock_response.data:
        raise HTTPException(
            status_code=404,
            detail="General Academic mock not found.",
        )

    mock = mock_response.data

    mapping_response = (
        supabase
        .table("mock_test_questions")
        .select(
            "question_id,question_order"
        )
        .eq("mock_test_id", request.mock_id)
        .order("question_order")
        .execute()
    )

    mappings = mapping_response.data or []

    if len(mappings) != TOTAL_QUESTIONS:
        raise HTTPException(
            status_code=500,
            detail="Invalid General Academic mock.",
        )

    allowed_ids = {
        row["question_id"]
        for row in mappings
    }

    submitted_ids = [
        answer.question_id
        for answer in request.answers
    ]

    if len(submitted_ids) != len(set(submitted_ids)):
        raise HTTPException(
            status_code=400,
            detail="Duplicate question IDs in submission.",
        )

    if not set(submitted_ids).issubset(allowed_ids):
        raise HTTPException(
            status_code=400,
            detail="Submission contains a question outside the mock.",
        )

    question_response = (
        supabase
        .table("questions")
        .select(
            "id,category,difficulty,correct_answer"
        )
        .in_("id", list(allowed_ids))
        .eq("category", CATEGORY)
        .eq("validation_status", "verified")
        .eq("is_active", True)
        .execute()
    )

    questions = {
        row["id"]: row
        for row in (question_response.data or [])
    }

    if len(questions) != TOTAL_QUESTIONS:
        raise HTTPException(
            status_code=500,
            detail="Some mock questions are unavailable.",
        )

    correct_count = 0
    incorrect_count = 0
    unanswered_count = 0

    difficulty_stats = {
        "easy": {
            "total": 0,
            "correct": 0,
            "incorrect": 0,
            "unanswered": 0,
            "accuracy": 0,
        },
        "medium": {
            "total": 0,
            "correct": 0,
            "incorrect": 0,
            "unanswered": 0,
            "accuracy": 0,
        },
        "hard": {
            "total": 0,
            "correct": 0,
            "incorrect": 0,
            "unanswered": 0,
            "accuracy": 0,
        },
    }

    answer_map = {
        answer.question_id: answer
        for answer in request.answers
    }

    question_attempt_rows = []

    for mapping in mappings:

        question_id = mapping["question_id"]
        question = questions[question_id]
        answer = answer_map.get(question_id)

        difficulty = question.get("difficulty")

        if difficulty in difficulty_stats:
            difficulty_stats[difficulty]["total"] += 1

        selected = (
            answer.selected_answer
            if answer
            else None
        )

        time_spent = (
            answer.time_spent_seconds
            if answer
            else 0
        )

        correct_answer = str(
            question.get("correct_answer") or ""
        ).strip()

        if not selected:
            is_correct = None
            unanswered_count += 1

            if difficulty in difficulty_stats:
                difficulty_stats[difficulty][
                    "unanswered"
                ] += 1

        else:

            is_correct = (
                str(selected).strip().upper()
                == correct_answer.upper()
            )

            if is_correct:
                correct_count += 1

                if difficulty in difficulty_stats:
                    difficulty_stats[difficulty][
                        "correct"
                    ] += 1

            else:
                incorrect_count += 1

                if difficulty in difficulty_stats:
                    difficulty_stats[difficulty][
                        "incorrect"
                    ] += 1

        question_attempt_rows.append(
            {
                "user_id": user_id,
                "attempt_id": None,
                "question_id": question_id,
                "selected_answer": selected,
                "is_correct": is_correct,
                "time_spent_seconds": time_spent,
                "answered_at": datetime.now(
                    timezone.utc
                ).isoformat(),
            }
        )

    score = round(
        correct_count / TOTAL_QUESTIONS * 100,
        2,
    )

    for stats in difficulty_stats.values():

        answered = (
            stats["correct"]
            + stats["incorrect"]
        )

        stats["accuracy"] = (
            round(
                stats["correct"] / answered * 100,
                2,
            )
            if answered
            else 0
        )

    now = datetime.now(timezone.utc).isoformat()

    attempt_response = (
        supabase
        .table("mock_test_attempts")
        .insert(
            {
                "user_id": user_id,
                "mock_test_id": request.mock_id,
                "score": score,
                "total_questions": TOTAL_QUESTIONS,
                "correct_answers": correct_count,
                "incorrect_answers": incorrect_count,
                "unanswered_answers": unanswered_count,
                "total_time_seconds": min(
                    request.total_time_seconds,
                    DURATION_MINUTES * 60,
                ),
                "status": "completed",
                "completed_at": now,
            }
        )
        .execute()
    )

    if not attempt_response.data:
        raise HTTPException(
            status_code=500,
            detail="Failed to save mock attempt.",
        )

    attempt = attempt_response.data[0]
    attempt_id = attempt["id"]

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
        ) != TOTAL_QUESTIONS:

            raise RuntimeError(
                "Not all question attempts were saved."
            )

    except Exception as exc:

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

    # Update long-term progress for every question
    # exposed by the mock.
    for mapping in mappings:

        question_id = mapping["question_id"]
        answer = answer_map.get(question_id)

        if not answer:
            # Still count exposure.
            progress = (
                supabase
                .table("user_question_progress")
                .select(
                    "times_seen,times_answered,times_correct"
                )
                .eq("user_id", user_id)
                .eq("question_id", question_id)
                .maybe_single()
                .execute()
            )

            if progress.data:
                row = progress.data

                (
                    supabase
                    .table("user_question_progress")
                    .update(
                        {
                            "times_seen": (
                                int(row.get("times_seen") or 0)
                                + 1
                            )
                        }
                    )
                    .eq("user_id", user_id)
                    .eq("question_id", question_id)
                    .execute()
                )

            else:
                (
                    supabase
                    .table("user_question_progress")
                    .insert(
                        {
                            "user_id": user_id,
                            "question_id": question_id,
                            "times_seen": 1,
                            "times_answered": 0,
                            "times_correct": 0,
                            "last_seen_at": now,
                        }
                    )
                    .execute()
                )

            continue

        selected = answer.selected_answer

        question = questions[question_id]

        correct = False

        if selected:
            correct = (
                str(selected).strip().upper()
                == str(
                    question.get("correct_answer") or ""
                ).strip().upper()
            )

        progress = (
            supabase
            .table("user_question_progress")
            .select(
                "times_seen,times_answered,times_correct"
            )
            .eq("user_id", user_id)
            .eq("question_id", question_id)
            .maybe_single()
            .execute()
        )

        if progress.data:

            row = progress.data

            (
                supabase
                .table("user_question_progress")
                .update(
                    {
                        "times_seen": (
                            int(row.get("times_seen") or 0)
                            + 1
                        ),
                        "times_answered": (
                            int(row.get("times_answered") or 0)
                            + (1 if selected else 0)
                        ),
                        "times_correct": (
                            int(row.get("times_correct") or 0)
                            + (1 if correct else 0)
                        ),
                        "last_seen_at": now,
                        "last_answered_at": (
                            now if selected else None
                        ),
                    }
                )
                .eq("user_id", user_id)
                .eq("question_id", question_id)
                .execute()
            )

        else:

            (
                supabase
                .table("user_question_progress")
                .insert(
                    {
                        "user_id": user_id,
                        "question_id": question_id,
                        "times_seen": 1,
                        "times_answered": (
                            1 if selected else 0
                        ),
                        "times_correct": (
                            1 if correct else 0
                        ),
                        "last_seen_at": now,
                        "last_answered_at": (
                            now if selected else None
                        ),
                    }
                )
                .execute()
            )

    return {
        "attempt": {
            "id": attempt_id,
            "mock_test_id": request.mock_id,
            "status": "completed",
            "completed_at": now,
        },
        "result": {
            "score": score,
            "accuracy": score,
            "total_questions": TOTAL_QUESTIONS,
            "correct_answers": correct_count,
            "incorrect_answers": incorrect_count,
            "unanswered_answers": unanswered_count,
            "total_time_seconds": min(
                request.total_time_seconds,
                DURATION_MINUTES * 60,
            ),
        },
        "difficulty_stats": difficulty_stats,
    }
