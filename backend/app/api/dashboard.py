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

        # ====================================================
        # QUESTION BANK PROGRESS
        # ====================================================

        progress_response = (
            supabase.table("user_question_progress")
            .select(
                "question_id,times_seen,times_answered,"
                "times_correct,last_seen_at,last_answered_at"
            )
            .eq("user_id", user_id)
            .execute()
        )

        progress_rows = progress_response.data or []

        progress_question_ids = list(
            {
                row["question_id"]
                for row in progress_rows
                if row.get("question_id")
            }
        )

        progress_questions = {}

        if progress_question_ids:
            progress_questions_response = (
                supabase.table("questions")
                .select("id,category,difficulty,subtopic")
                .in_("id", progress_question_ids)
                .execute()
            )

            progress_questions = {
                q["id"]: q
                for q in (progress_questions_response.data or [])
            }

        question_bank_progress = {
            "figure_sequence": {
                "name": "Figure Sequences",
                "total_bank": 0,
                "completed": 0,
                "seen": 0,
                "correct": 0,
                "attempts": 0,
                "accuracy": 0,
                "unlock": 100,
                "next_unlock": 500,
                "remaining": 100,
                "progress_percent": 0,
            },
            "mathematical_equation": {
                "name": "Mathematical Equations",
                "total_bank": 0,
                "completed": 0,
                "seen": 0,
                "correct": 0,
                "attempts": 0,
                "accuracy": 0,
                "unlock": 100,
                "next_unlock": 500,
                "remaining": 100,
                "progress_percent": 0,
            },
            "latin_square": {
                "name": "Latin Squares",
                "total_bank": 0,
                "completed": 0,
                "seen": 0,
                "correct": 0,
                "attempts": 0,
                "accuracy": 0,
                "unlock": 100,
                "next_unlock": 500,
                "remaining": 100,
                "progress_percent": 0,
            },
            "general_academic": {
                "name": "General Academic",
                "total_bank": 0,
                "completed": 0,
                "seen": 0,
                "correct": 0,
                "attempts": 0,
                "accuracy": 0,
                "unlock": 100,
                "next_unlock": 500,
                "remaining": 100,
                "progress_percent": 0,
            },
        }

        # Dynamic verified/active bank counts.
        for category in question_bank_progress:
            try:
                count_response = (
                    supabase.table("questions")
                    .select("id", count="exact", head=True)
                    .eq("category", category)
                    .eq("validation_status", "verified")
                    .eq("is_active", True)
                    .execute()
                )

                question_bank_progress[category]["total_bank"] = (
                    int(count_response.count or 0)
                )
            except Exception as count_exc:
                print(
                    "QUESTION BANK COUNT ERROR:",
                    category,
                    repr(count_exc),
                    flush=True,
                )

        # Calculate user progress.
        for row in progress_rows:
            question = progress_questions.get(row.get("question_id"))

            if not question:
                continue

            category = question.get("category")

            if category not in question_bank_progress:
                continue

            item = question_bank_progress[category]

            seen = int(row.get("times_seen") or 0)
            answered = int(row.get("times_answered") or 0)
            correct = int(row.get("times_correct") or 0)

            item["seen"] += seen
            item["attempts"] += answered
            item["correct"] += correct

            # One completed question means the student has answered
            # that unique question at least once.
            if answered > 0:
                item["completed"] += 1

        for item in question_bank_progress.values():
            completed = item["completed"]
            attempts = item["attempts"]

            item["accuracy"] = (
                round(item["correct"] / attempts * 100, 2)
                if attempts
                else 0
            )

            if completed < 100:
                item["unlock"] = 100
                item["next_unlock"] = 500
                item["remaining"] = 100 - completed
            elif completed < 500:
                item["unlock"] = 500
                item["next_unlock"] = 1000
                item["remaining"] = 500 - completed
            elif completed < 1000:
                item["unlock"] = 1000
                item["next_unlock"] = 5000
                item["remaining"] = 1000 - completed
            else:
                item["unlock"] = 5000
                item["next_unlock"] = None
                item["remaining"] = 0

            bank_total = item["total_bank"] or 0

            item["progress_percent"] = (
                round(
                    min(completed, bank_total)
                    / bank_total
                    * 100,
                    2,
                )
                if bank_total
                else 0
            )

        total_bank_questions = sum(
            item["total_bank"]
            for item in question_bank_progress.values()
        )

        total_completed_questions = sum(
            item["completed"]
            for item in question_bank_progress.values()
        )

        total_question_attempts = sum(
            item["attempts"]
            for item in question_bank_progress.values()
        )

        total_question_correct = sum(
            item["correct"]
            for item in question_bank_progress.values()
        )

        question_bank_overall = {
            "total_bank": total_bank_questions,
            "completed": total_completed_questions,
            "attempts": total_question_attempts,
            "correct": total_question_correct,
            "accuracy": (
                round(
                    total_question_correct
                    / total_question_attempts
                    * 100,
                    2,
                )
                if total_question_attempts
                else 0
            ),
            "progress_percent": (
                round(
                    min(
                        total_completed_questions,
                        total_bank_questions,
                    )
                    / total_bank_questions
                    * 100,
                    2,
                )
                if total_bank_questions
                else 0
            ),
        }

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
            "question_bank_progress": question_bank_progress,
            "question_bank_overall": question_bank_overall,
        }

    except Exception as exc:
        print("DASHBOARD ERROR:", repr(exc), flush=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to load dashboard data.",
        )
