from fastapi import APIRouter, Depends

from app.core.auth import get_current_user
from app.core.supabase import supabase


router = APIRouter(
    prefix="/api/bank",
    tags=["Question Bank"],
)


@router.get("/stats")
def bank_stats(
    current_user: dict = Depends(get_current_user),
):
    response = supabase.rpc(
        "get_question_bank_stats"
    ).execute()

    rows = response.data or []

    result = {}

    for row in rows:
        result[row["category"]] = {
            "total": row["total"],
            "easy": row["easy"],
            "medium": row["medium"],
            "hard": row["hard"],
        }

    total = sum(
        item["total"]
        for item in result.values()
    )

    return {
        "total": total,
        "categories": result,
    }
