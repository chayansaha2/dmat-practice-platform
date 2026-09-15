from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_user
from app.core.supabase import supabase

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def get_dashboard_summary(user=Depends(get_current_user)):
    user_id = user["id"]

    try:
        attempts_response = (
            supabase.table("mock_test_attempts")
            .select(
                "id,mock_test_id,score,total_questions,"
                "correct_answers,incorrect_answers,unanswered_answers,"
                "total_time_seconds,status,created_at"
            )
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )

        attempts = attempts_response.data or []

        total_attempts = len(attempts)

        if total_attempts:
            average_accuracy = round(
                sum(float(a.get("score") or 0) for a in attempts)
                / total_attempts,
                2,
            )

            best_score = max(
                float(a.get("score") or 0) for a in attempts
            )

            latest_score = float(attempts[0].get("score") or 0)

            total_questions = sum(
                int(a.get("total_questions") or 0)
                for a in attempts
            )

            total_correct = sum(
                int(a.get("correct_answers") or 0)
                for a in attempts
            )

            total_incorrect = sum(
                int(a.get("incorrect_answers") or 0)
                for a in attempts
            )

            total_unanswered = sum(
                int(a.get("unanswered_answers") or 0)
                for a in attempts
            )

            total_time_seconds = sum(
                int(a.get("total_time_seconds") or 0)
                for a in attempts
            )
        else:
            average_accuracy = 0
            best_score = 0
            latest_score = 0
            total_questions = 0
            total_correct = 0
            total_incorrect = 0
            total_unanswered = 0
            total_time_seconds = 0

        question_attempts_response = (
            supabase.table("question_attempts")
            .select(
                "id,question_id,selected_answer,is_correct,"
                "time_spent_seconds,answered_at,attempt_id"
            )
            .eq("user_id", user_id)
            .not_.is_("attempt_id", "null")
            .execute()
        )

        question_attempts = question_attempts_response.data or []

        section_names = {
            "figure_sequence": "Figure Sequences",
            "mathematical_equation": "Mathematical Equations",
            "latin_square": "Latin Squares",
        }

        question_ids = list(
            {
                item["question_id"]
                for item in question_attempts
                if item.get("question_id")
            }
        )

        questions_by_id = {}

        if question_ids:
            questions_response = (
                supabase.table("questions")
                .select("id,category,subtopic,difficulty")
                .in_("id", question_ids)
                .execute()
            )

            for q in questions_response.data or []:
                questions_by_id[q["id"]] = q

        section_stats = {
            "figure_sequence": {
                "name": "Figure Sequences",
                "total": 0,
                "correct": 0,
                "incorrect": 0,
                "unanswered": 0,
                "accuracy": 0,
            },
            "mathematical_equation": {
                "name": "Mathematical Equations",
                "total": 0,
                "correct": 0,
                "incorrect": 0,
                "unanswered": 0,
                "accuracy": 0,
            },
            "latin_square": {
                "name": "Latin Squares",
                "total": 0,
                "correct": 0,
                "incorrect": 0,
                "unanswered": 0,
                "accuracy": 0,
            },
        }

        difficulty_stats = {
            "easy": {"total": 0, "correct": 0, "accuracy": 0},
            "medium": {"total": 0, "correct": 0, "accuracy": 0},
            "hard": {"total": 0, "correct": 0, "accuracy": 0},
        }

        for attempt in question_attempts:
            question_id = attempt.get("question_id")
            question_info = questions_by_id.get(question_id)

            if not question_info:
                continue

            category = question_info.get("category")

            if category not in section_stats:
                continue

            section = section_stats[category]

            section["total"] += 1

            if attempt.get("is_correct") is True:
                section["correct"] += 1
            elif attempt.get("is_correct") is False:
                section["incorrect"] += 1
            else:
                section["unanswered"] += 1

            difficulty = question_info.get("difficulty")

            if difficulty in difficulty_stats:
                difficulty_stats[difficulty]["total"] += 1

                if attempt.get("is_correct") is True:
                    difficulty_stats[difficulty]["correct"] += 1

        for section in section_stats.values():
            if section["total"]:
                section["accuracy"] = round(
                    section["correct"] / section["total"] * 100,
                    2,
                )

        for difficulty in difficulty_stats.values():
            if difficulty["total"]:
                difficulty["accuracy"] = round(
                    difficulty["correct"]
                    / difficulty["total"]
                    * 100,
                    2,
                )

        accuracy_history = []

        for attempt in reversed(attempts):
            accuracy_history.append(
                {
                    "date": attempt.get("created_at"),
                    "score": float(attempt.get("score") or 0),
                    "correct": int(
                        attempt.get("correct_answers") or 0
                    ),
                    "incorrect": int(
                        attempt.get("incorrect_answers") or 0
                    ),
                    "unanswered": int(
                        attempt.get("unanswered_answers") or 0
                    ),
                }
            )

        return {
            "summary": {
                "total_attempts": total_attempts,
                "average_accuracy": average_accuracy,
                "best_score": best_score,
                "latest_score": latest_score,
                "total_questions": total_questions,
                "total_correct": total_correct,
                "total_incorrect": total_incorrect,
                "total_unanswered": total_unanswered,
                "total_time_seconds": total_time_seconds,
            },
            "section_stats": section_stats,
            "difficulty_stats": difficulty_stats,
            "accuracy_history": accuracy_history,
            "recent_attempts": attempts[:10],
        }

    except Exception as exc:
        print("DASHBOARD ERROR:", repr(exc), flush=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to load dashboard data.",
        )
