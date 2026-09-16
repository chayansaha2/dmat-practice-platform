from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import get_current_user
from app.core.supabase import supabase


router = APIRouter(
    prefix="/api/progress",
    tags=["Progress"],
)


def get_unlock_level(answered: int):
    if answered < 100:
        return {
            "unlocked": 100,
            "next": 500,
            "remaining": 100 - answered,
        }

    if answered < 500:
        return {
            "unlocked": 500,
            "next": 1000,
            "remaining": 500 - answered,
        }

    if answered < 1000:
        return {
            "unlocked": 1000,
            "next": 5000,
            "remaining": 1000 - answered,
        }

    return {
        "unlocked": 5000,
        "next": None,
        "remaining": 0,
    }


@router.get("/summary")
def progress_summary(
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]

    response = (
        supabase
        .table("user_question_progress")
        .select(
            "question_id,times_seen,times_answered,"
            "times_correct,last_seen_at,last_answered_at"
        )
        .eq("user_id", user_id)
        .execute()
    )

    rows = response.data or []

    question_ids = [row["question_id"] for row in rows]

    question_map = {}

    if question_ids:
        questions_response = (
            supabase
            .table("questions")
            .select("id,category,difficulty,subtopic")
            .in_("id", question_ids)
            .execute()
        )

        question_map = {
            q["id"]: q
            for q in (questions_response.data or [])
        }

    categories = {
        "figure_sequence": {
            "answered": 0,
            "correct": 0,
            "seen": 0,
        },
        "mathematical_equation": {
            "answered": 0,
            "correct": 0,
            "seen": 0,
        },
        "latin_square": {
            "answered": 0,
            "correct": 0,
            "seen": 0,
        },
        "general_academic": {
            "answered": 0,
            "correct": 0,
            "seen": 0,
        },
    }

    for row in rows:
        question = question_map.get(row["question_id"])

        if not question:
            continue

        category = question["category"]

        if category not in categories:
            continue

        categories[category]["answered"] += row["times_answered"]
        categories[category]["correct"] += row["times_correct"]
        categories[category]["seen"] += row["times_seen"]

    for value in categories.values():
        answered = value["answered"]
        value["accuracy"] = (
            round((value["correct"] / answered) * 100, 2)
            if answered
            else 0
        )
        value["unlock"] = get_unlock_level(answered)

    total_answered = sum(
        value["answered"]
        for value in categories.values()
    )

    total_correct = sum(
        value["correct"]
        for value in categories.values()
    )

    return {
        "total_answered": total_answered,
        "total_correct": total_correct,
        "total_seen": sum(
            value["seen"]
            for value in categories.values()
        ),
        "accuracy": (
            round(
                (total_correct / total_answered) * 100,
                2,
            )
            if total_answered
            else 0
        ),
        "categories": categories,
    }
