from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.core.supabase import supabase


router = APIRouter(
    prefix="/api/questions",
    tags=["Questions"],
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


SAFE_FIELDS = (
    "id, category, subtopic, difficulty, "
    "question_text, question_data, options"
)


def make_safe_question(question: dict) -> dict:
    """
    Return only fields that are safe to expose to the frontend.
    Correct answers and solutions remain backend-only.
    """
    return {
        "id": question["id"],
        "category": question["category"],
        "subtopic": question.get("subtopic"),
        "difficulty": question["difficulty"],
        "question_text": question.get("question_text"),
        "question_data": question.get("question_data"),
        "options": question["options"],
    }


@router.get("")
def get_questions(
    category: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
):
    if category and category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category: {category}",
        )

    if difficulty and difficulty not in VALID_DIFFICULTIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid difficulty: {difficulty}",
        )

    query = (
        supabase
        .table("questions")
        .select(SAFE_FIELDS)
        .eq("validation_status", "verified")
        .eq("is_active", True)
    )

    if category:
        query = query.eq("category", category)

    if difficulty:
        query = query.eq("difficulty", difficulty)

    response = query.limit(limit).execute()

    return {
        "count": len(response.data),
        "questions": [
            make_safe_question(q)
            for q in response.data
        ],
    }


@router.get("/random")
def get_random_question(
    category: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
):
    if category and category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category: {category}",
        )

    if difficulty and difficulty not in VALID_DIFFICULTIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid difficulty: {difficulty}",
        )

    query = (
        supabase
        .table("questions")
        .select(SAFE_FIELDS)
        .eq("validation_status", "verified")
        .eq("is_active", True)
    )

    if category:
        query = query.eq("category", category)

    if difficulty:
        query = query.eq("difficulty", difficulty)

    # Fetch a small pool and select one randomly.
    response = query.limit(50).execute()

    if not response.data:
        raise HTTPException(
            status_code=404,
            detail="No matching questions found.",
        )

    import random

    question = random.choice(response.data)

    return make_safe_question(question)


@router.get("/{question_id}")
def get_question(question_id: str):
    response = (
        supabase
        .table("questions")
        .select(SAFE_FIELDS)
        .eq("id", question_id)
        .eq("validation_status", "verified")
        .eq("is_active", True)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise HTTPException(
            status_code=404,
            detail="Question not found.",
        )

    return make_safe_question(response.data[0])
