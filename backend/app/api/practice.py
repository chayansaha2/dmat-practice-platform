import random
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.supabase import supabase
from app.core.auth import get_current_user


router = APIRouter(
    prefix="/api/practice",
    tags=["Practice"],
)


VALID_CATEGORIES = {
    "figure_sequence",
    "mathematical_equation",
    "latin_square",
    "general_academic",
}

VALID_DIFFICULTIES = {
    "easy",
    "medium",
    "hard",
}


class StartPracticeRequest(BaseModel):
    category: str
    difficulty: Optional[str] = None
    question_count: int = Field(default=10, ge=1, le=1000)


class SubmitAnswerRequest(BaseModel):
    question_id: str
    answer: str
    time_spent_seconds: int = Field(default=0, ge=0)


def make_safe_question(question: dict) -> dict:
    """
    Return only information the student is allowed
    to see before answering.
    """

    return {
        "id": question["id"],
        "category": question["category"],
        "subtopic": question.get("subtopic"),
        "difficulty": question["difficulty"],
        "question_text": question.get("question_text"),
        "options": question.get("options"),
        "question_data": question.get("question_data"),
    }


def fetch_questions(
    user_id: str,
    category: str,
    difficulty: Optional[str],
    question_count: int,
):
    """
    Fast user-aware selection.

    Priority:
    1. Unseen questions
    2. Previously seen weak questions

    Unlock levels:
    100 -> 500 -> 1000 -> 5000
    """

    rpc_response = supabase.rpc(
        "get_practice_question_ids",
        {
            "p_user_id": user_id,
            "p_category": category,
            "p_difficulty": difficulty,
            "p_count": question_count,
        },
    ).execute()

    rows = rpc_response.data or []

    question_ids = [
        row["question_id"]
        for row in rows
    ]

    if len(question_ids) < question_count:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Only {len(question_ids)} questions are "
                f"available for your current unlocked bank."
            ),
        )

    response = (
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

    questions = response.data or []

    question_map = {
        question["id"]: question
        for question in questions
    }

    ordered = [
        question_map[question_id]
        for question_id in question_ids
        if question_id in question_map
    ]

    if len(ordered) < question_count:
        raise HTTPException(
            status_code=500,
            detail="Question selection could not be completed.",
        )

    return ordered[:question_count]

def get_owned_session(session_id: str, user_id: str):
    """
    Fetch a practice session only if it belongs to
    the currently authenticated user.
    """

    response = (
        supabase
        .table("practice_sessions")
        .select(
            "id,user_id,category,difficulty,question_count,"
            "current_index,started_at,completed_at,status"
        )
        .eq("id", session_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=404,
            detail="Practice session not found.",
        )

    return response.data[0]


def get_correct_answer(question: dict) -> str:
    """
    Get the normalized correct answer stored in Supabase.
    All four question categories use the `correct_answer` column.
    """

    correct_answer = question.get("correct_answer")

    if correct_answer is None:
        raise HTTPException(
            status_code=500,
            detail="Question has no valid correct answer.",
        )

    return str(correct_answer)


@router.post("/start")
def start_practice(
    request: StartPracticeRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Start a new authenticated practice session.
    """

    if request.category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category: {request.category}",
        )

    if (
        request.difficulty
        and request.difficulty not in VALID_DIFFICULTIES
    ):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid difficulty: {request.difficulty}",
        )

    questions = fetch_questions(
        user_id=current_user["id"],
        category=request.category,
        difficulty=request.difficulty,
        question_count=request.question_count,
    )

    session_response = (
        supabase
        .table("practice_sessions")
        .insert({
            "user_id": current_user["id"],
            "category": request.category,
            "difficulty": request.difficulty,
            "question_count": request.question_count,
            "current_index": 0,
            "status": "active",
        })
        .execute()
    )

    if not session_response.data:
        raise HTTPException(
            status_code=500,
            detail="Could not create practice session.",
        )

    session = session_response.data[0]
    session_id = session["id"]

    session_question_rows = [
        {
            "session_id": session_id,
            "question_id": question["id"],
            "question_order": index,
        }
        for index, question in enumerate(questions)
    ]

    link_response = (
        supabase
        .table("practice_session_questions")
        .insert(session_question_rows)
        .execute()
    )

    # Record exposure for all questions in ONE database request.
    now = datetime.now(timezone.utc).isoformat()

    exposure_rows = [
        {
            "user_id": current_user["id"],
            "question_id": question["id"],
            "times_seen": 1,
            "times_answered": 0,
            "times_correct": 0,
            "last_seen_at": now,
        }
        for question in questions
    ]

    if exposure_rows:
        existing_response = (
            supabase
            .table("user_question_progress")
            .select("question_id,times_seen")
            .eq("user_id", current_user["id"])
            .in_(
                "question_id",
                [q["id"] for q in questions],
            )
            .execute()
        )

        existing = {
            row["question_id"]: row
            for row in (existing_response.data or [])
        }

        upsert_rows = []

        for question in questions:
            question_id = question["id"]

            if question_id in existing:
                upsert_rows.append({
                    "user_id": current_user["id"],
                    "question_id": question_id,
                    "times_seen": existing[question_id]["times_seen"] + 1,
                    "last_seen_at": now,
                })
            else:
                upsert_rows.append({
                    "user_id": current_user["id"],
                    "question_id": question_id,
                    "times_seen": 1,
                    "times_answered": 0,
                    "times_correct": 0,
                    "last_seen_at": now,
                })

        (
            supabase
            .table("user_question_progress")
            .upsert(
                upsert_rows,
                on_conflict="user_id,question_id",
            )
            .execute()
        )

    if not link_response.data:
        (
            supabase
            .table("practice_sessions")
            .delete()
            .eq("id", session_id)
            .eq("user_id", current_user["id"])
            .execute()
        )

        raise HTTPException(
            status_code=500,
            detail="Could not attach questions to session.",
        )

    return {
        "session_id": session_id,
        "category": request.category,
        "difficulty": request.difficulty,
        "total_questions": len(questions),
        "current_index": 0,
        "status": "active",
        "questions": [
            make_safe_question(question)
            for question in questions
        ],
    }


@router.get("/{session_id}")
def get_practice_session(
    session_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Get a practice session belonging to the authenticated user.
    """

    session = get_owned_session(
        session_id,
        current_user["id"],
    )

    links_response = (
        supabase
        .table("practice_session_questions")
        .select("question_id,question_order")
        .eq("session_id", session_id)
        .order("question_order")
        .execute()
    )

    links = links_response.data or []

    if not links:
        raise HTTPException(
            status_code=404,
            detail="No questions found for this session.",
        )

    question_ids = [row["question_id"] for row in links]

    questions_response = (
        supabase
        .table("questions")
        .select(
            "id,category,subtopic,difficulty,"
            "question_text,question_data,options"
        )
        .in_("id", question_ids)
        .eq("validation_status", "verified")
        .execute()
    )

    question_map = {
        question["id"]: question
        for question in (questions_response.data or [])
    }

    ordered_questions = []

    for row in links:
        question = question_map.get(row["question_id"])

        if question:
            ordered_questions.append(
                make_safe_question(question)
            )

    return {
        "session": session,
        "questions": ordered_questions,
    }


@router.post("/{session_id}/answer")
def submit_answer(
    session_id: str,
    request: SubmitAnswerRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Submit an answer, calculate correctness and persist
    the attempt for dashboard/statistics.
    """

    session = get_owned_session(
        session_id,
        current_user["id"],
    )

    if session["status"] != "active":
        raise HTTPException(
            status_code=400,
            detail="Practice session is not active.",
        )

    link_response = (
        supabase
        .table("practice_session_questions")
        .select("question_id,question_order")
        .eq("session_id", session_id)
        .eq("question_id", request.question_id)
        .limit(1)
        .execute()
    )

    if not link_response.data:
        raise HTTPException(
            status_code=400,
            detail="Question does not belong to this session.",
        )

    question_response = (
        supabase
        .table("questions")
        .select(
            "id,category,correct_answer,explanation"
        )
        .eq("id", request.question_id)
        .eq("validation_status", "verified")
        .limit(1)
        .execute()
    )

    if not question_response.data:
        raise HTTPException(
            status_code=404,
            detail="Question not found.",
        )

    question = question_response.data[0]

    correct_answer = get_correct_answer(question)

    is_correct = (
        request.answer.strip().upper()
        == correct_answer.strip().upper()
    )

    answered_at = datetime.now(timezone.utc).isoformat()

    # Check whether this question has already been answered
    existing_attempt = (
        supabase
        .table("question_attempts")
        .select("id")
        .eq("session_id", session_id)
        .eq("question_id", request.question_id)
        .limit(1)
        .execute()
    )

    if existing_attempt.data:
        # Allow the user to change their answer.
        (
            supabase
            .table("question_attempts")
            .update({
                "selected_answer": request.answer,
                "is_correct": is_correct,
                "time_spent_seconds": request.time_spent_seconds,
                "answered_at": answered_at,
            })
            .eq("id", existing_attempt.data[0]["id"])
            .execute()
        )

    else:
        (
            supabase
            .table("question_attempts")
            .insert({
                "user_id": current_user["id"],
                "attempt_id": None,
                "question_id": request.question_id,
                "session_id": session_id,
                "selected_answer": request.answer,
                "is_correct": is_correct,
                "time_spent_seconds": request.time_spent_seconds,
                "answered_at": answered_at,
            })
            .execute()
        )

    # Update long-term per-user question progress.
    progress_response = (
        supabase
        .table("user_question_progress")
        .select(
            "question_id,times_seen,times_answered,times_correct"
        )
        .eq("user_id", current_user["id"])
        .eq("question_id", request.question_id)
        .limit(1)
        .execute()
    )

    progress_now = datetime.now(timezone.utc).isoformat()

    if progress_response.data:
        progress = progress_response.data[0]

        supabase.table(
            "user_question_progress"
        ).update({
            "times_seen": max(progress["times_seen"], 1),
            "times_answered": progress["times_answered"] + 1,
            "times_correct": (
                progress["times_correct"] +
                (1 if is_correct else 0)
            ),
            "last_answered_at": progress_now,
        }).eq(
            "user_id", current_user["id"]
        ).eq(
            "question_id", request.question_id
        ).execute()
    else:
        supabase.table(
            "user_question_progress"
        ).insert({
            "user_id": current_user["id"],
            "question_id": request.question_id,
            "times_seen": 1,
            "times_answered": 1,
            "times_correct": 1 if is_correct else 0,
            "last_seen_at": progress_now,
            "last_answered_at": progress_now,
        }).execute()

    # Find the question's position in this session.
    question_order = link_response.data[0]["question_order"]

    next_index = min(
        question_order + 1,
        session["question_count"],
    )

    (
        supabase
        .table("practice_sessions")
        .update({
            "current_index": next_index,
        })
        .eq("id", session_id)
        .eq("user_id", current_user["id"])
        .execute()
    )

    return {
        "session_id": session_id,
        "question_id": request.question_id,
        "answer": request.answer,
        "correct": is_correct,
        "score": 1 if is_correct else 0,
        "correct_answer": correct_answer,
        "explanation": question.get("explanation"),
        "time_spent_seconds": request.time_spent_seconds,
        "saved": True,
    }


@router.post("/{session_id}/finish")
def finish_practice(
    session_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Finish an authenticated practice session.
    """

    session = get_owned_session(
        session_id,
        current_user["id"],
    )

    if session["status"] != "active":
        raise HTTPException(
            status_code=400,
            detail="Practice session is already finished.",
        )

    now = datetime.now(timezone.utc).isoformat()

    response = (
        supabase
        .table("practice_sessions")
        .update({
            "status": "completed",
            "completed_at": now,
        })
        .eq("id", session_id)
        .eq("user_id", current_user["id"])
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=500,
            detail="Could not finish practice session.",
        )

    return {
        "session_id": session_id,
        "status": "completed",
        "completed_at": now,
    }
