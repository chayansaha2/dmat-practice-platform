from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_current_user
from app.core.supabase import supabase

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def get_dashboard_summary(user=Depends(get_current_user)):
    user_id = user["id"]

    # Always return a usable dashboard payload.
    attempts = []
    question_attempts = []
    questions_by_id = {}

    # ---------------------------------------------------------
    # 1. CORE + GENERAL MOCK ATTEMPTS
    # ---------------------------------------------------------
    try:
        response = (
            supabase
            .table("mock_test_attempts")
            .select(
                "id,mock_test_id,score,total_questions,"
                "correct_answers,incorrect_answers,"
                "unanswered_answers,total_time_seconds,"
                "status,created_at"
            )
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        attempts = response.data or []
    except Exception as exc:
        print("DASHBOARD MOCK ATTEMPTS ERROR:", repr(exc), flush=True)

        # Fallback without optional columns.
        try:
            response = (
                supabase
                .table("mock_test_attempts")
                .select(
                    "id,mock_test_id,score,total_questions,"
                    "correct_answers,incorrect_answers,"
                    "unanswered_answers,total_time_seconds"
                )
                .eq("user_id", user_id)
                .execute()
            )
            attempts = response.data or []
        except Exception as fallback_exc:
            print(
                "DASHBOARD MOCK ATTEMPTS FALLBACK ERROR:",
                repr(fallback_exc),
                flush=True,
            )
            attempts = []

    # ---------------------------------------------------------
    # 2. QUESTION ATTEMPTS
    # ---------------------------------------------------------
    try:
        response = (
            supabase
            .table("question_attempts")
            .select(
                "id,question_id,selected_answer,is_correct,"
                "time_spent_seconds,answered_at,attempt_id"
            )
            .eq("user_id", user_id)
            .execute()
        )

        question_attempts = [
            row for row in (response.data or [])
            if row.get("attempt_id")
        ]
    except Exception as exc:
        print("DASHBOARD QUESTION ATTEMPTS ERROR:", repr(exc), flush=True)
        question_attempts = []

    # ---------------------------------------------------------
    # 3. QUESTION METADATA
    # ---------------------------------------------------------
    question_ids = list({
        row.get("question_id")
        for row in question_attempts
        if row.get("question_id")
    })

    if question_ids:
        try:
            response = (
                supabase
                .table("questions")
                .select("id,category,subtopic,difficulty")
                .in_("id", question_ids)
                .execute()
            )

            questions_by_id = {
                row["id"]: row
                for row in (response.data or [])
                if row.get("id")
            }
        except Exception as exc:
            print("DASHBOARD QUESTION METADATA ERROR:", repr(exc), flush=True)

    # ---------------------------------------------------------
    # 4. SUMMARY
    # ---------------------------------------------------------
    total_attempts = len(attempts)

    average_accuracy = (
        round(
            sum(float(row.get("score") or 0) for row in attempts)
            / total_attempts,
            2,
        )
        if total_attempts
        else 0
    )

    best_score = (
        max(float(row.get("score") or 0) for row in attempts)
        if attempts
        else 0
    )

    latest_score = (
        float(attempts[0].get("score") or 0)
        if attempts
        else 0
    )

    total_questions = sum(
        int(row.get("total_questions") or 0)
        for row in attempts
    )

    total_correct = sum(
        int(row.get("correct_answers") or 0)
        for row in attempts
    )

    total_incorrect = sum(
        int(row.get("incorrect_answers") or 0)
        for row in attempts
    )

    total_unanswered = sum(
        int(row.get("unanswered_answers") or 0)
        for row in attempts
    )

    total_time_seconds = sum(
        int(row.get("total_time_seconds") or 0)
        for row in attempts
    )

    # ---------------------------------------------------------
    # 5. SECTION PERFORMANCE
    # ---------------------------------------------------------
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
        "general_academic": {
            "name": "General Academic",
            "total": 0,
            "correct": 0,
            "incorrect": 0,
            "unanswered": 0,
            "accuracy": 0,
        },
    }

    difficulty_stats = {
        "easy": {"total": 0, "correct": 0, "incorrect": 0, "accuracy": 0},
        "medium": {"total": 0, "correct": 0, "incorrect": 0, "accuracy": 0},
        "hard": {"total": 0, "correct": 0, "incorrect": 0, "accuracy": 0},
    }

    for row in question_attempts:
        question = questions_by_id.get(row.get("question_id"))

        if not question:
            continue

        category = question.get("category")
        difficulty = question.get("difficulty")
        correct = row.get("is_correct")

        if category in section_stats:
            item = section_stats[category]
            item["total"] += 1

            if correct is True:
                item["correct"] += 1
            elif correct is False:
                item["incorrect"] += 1
            else:
                item["unanswered"] += 1

        if difficulty in difficulty_stats:
            item = difficulty_stats[difficulty]
            item["total"] += 1

            if correct is True:
                item["correct"] += 1
            elif correct is False:
                item["incorrect"] += 1

    for item in section_stats.values():
        answered = item["correct"] + item["incorrect"]
        item["accuracy"] = (
            round(item["correct"] / answered * 100, 2)
            if answered
            else 0
        )

    for item in difficulty_stats.values():
        answered = item["correct"] + item["incorrect"]
        item["accuracy"] = (
            round(item["correct"] / answered * 100, 2)
            if answered
            else 0
        )

    # ---------------------------------------------------------
    # 6. QUESTION BANK PROGRESS
    # ---------------------------------------------------------
    question_bank_progress = {}

    categories = [
        "figure_sequence",
        "mathematical_equation",
        "latin_square",
        "general_academic",
    ]

    for category in categories:
        question_bank_progress[category] = {
            "name": section_stats[category]["name"],
            "total_bank": 0,
            "completed": 0,
            "seen": 0,
            "correct": 0,
            "attempts": 0,
            "accuracy": 0,
            "progress_percent": 0,
            "unlocked": 100,
        }

        try:
            response = (
                supabase
                .table("questions")
                .select("id", count="exact", head=True)
                .eq("category", category)
                .eq("validation_status", "verified")
                .eq("is_active", True)
                .execute()
            )

            question_bank_progress[category]["total_bank"] = int(
                response.count or 0
            )
        except Exception as exc:
            print(
                "QUESTION BANK COUNT ERROR:",
                category,
                repr(exc),
                flush=True,
            )

    # Use progress table for completed questions.
    try:
        progress_response = (
            supabase
            .table("user_question_progress")
            .select(
                "question_id,times_seen,times_answered,times_correct"
            )
            .eq("user_id", user_id)
            .execute()
        )

        progress_rows = progress_response.data or []

        progress_ids = [
            row.get("question_id")
            for row in progress_rows
            if row.get("question_id")
        ]

        progress_questions = {}

        if progress_ids:
            metadata_response = (
                supabase
                .table("questions")
                .select("id,category")
                .in_("id", progress_ids)
                .execute()
            )

            progress_questions = {
                row["id"]: row
                for row in (metadata_response.data or [])
                if row.get("id")
            }

        for row in progress_rows:
            question = progress_questions.get(row.get("question_id"))

            if not question:
                continue

            category = question.get("category")

            if category not in question_bank_progress:
                continue

            item = question_bank_progress[category]

            item["seen"] += 1

            answered = int(row.get("times_answered") or 0)
            correct = int(row.get("times_correct") or 0)

            if answered > 0:
                item["completed"] += 1

            item["attempts"] += answered
            item["correct"] += correct

        for category, item in question_bank_progress.items():
            if item["attempts"]:
                item["accuracy"] = round(
                    item["correct"] / item["attempts"] * 100,
                    2,
                )

            if item["total_bank"]:
                item["progress_percent"] = round(
                    min(item["completed"], item["total_bank"])
                    / item["total_bank"]
                    * 100,
                    2,
                )

            completed = item["completed"]

            if completed < 100:
                item["unlocked"] = 100
            elif completed < 500:
                item["unlocked"] = 500
            elif completed < 1000:
                item["unlocked"] = 1000
            else:
                item["unlocked"] = 5000

    except Exception as exc:
        print(
            "QUESTION BANK PROGRESS ERROR:",
            repr(exc),
            flush=True,
        )

    # ---------------------------------------------------------
    # 7. OVERALL QUESTION BANK
    # ---------------------------------------------------------
    total_bank_questions = sum(
        item["total_bank"]
        for item in question_bank_progress.values()
    )

    total_completed_questions = sum(
        item["completed"]
        for item in question_bank_progress.values()
    )

    total_seen_questions = sum(
        item["seen"]
        for item in question_bank_progress.values()
    )

    total_bank_correct = sum(
        item["correct"]
        for item in question_bank_progress.values()
    )

    total_bank_attempts = sum(
        item["attempts"]
        for item in question_bank_progress.values()
    )

    question_bank_overall = {
        "total_bank": total_bank_questions,
        "completed": total_completed_questions,
        "seen": total_seen_questions,
        "correct": total_bank_correct,
        "attempts": total_bank_attempts,
        "accuracy": (
            round(
                total_bank_correct / total_bank_attempts * 100,
                2,
            )
            if total_bank_attempts
            else 0
        ),
        "progress_percent": (
            round(
                min(total_completed_questions, total_bank_questions)
                / total_bank_questions
                * 100,
                2,
            )
            if total_bank_questions
            else 0
        ),
    }

    # ---------------------------------------------------------
    # 8. ACCURACY HISTORY
    # ---------------------------------------------------------
    accuracy_history = []

    for row in reversed(attempts):
        accuracy_history.append({
            "date": row.get("created_at"),
            "accuracy": float(row.get("score") or 0),
            "score": float(row.get("score") or 0),
            "total_questions": int(row.get("total_questions") or 0),
        })

    accuracy_history = accuracy_history[-30:]

    # ---------------------------------------------------------
    # 9. GENERAL ACADEMIC MOCK RESULTS
    # ---------------------------------------------------------
    academic_mock_attempts = []

    try:
        tests_response = (
            supabase
            .table("mock_tests")
            .select("id")
            .eq("test_type", "general_academic")
            .execute()
        )

        academic_test_ids = [
            row["id"]
            for row in (tests_response.data or [])
            if row.get("id")
        ]

        if academic_test_ids:
            academic_response = (
                supabase
                .table("mock_test_attempts")
                .select(
                    "id,mock_test_id,user_id,score,total_questions,"
                    "correct_answers,incorrect_answers,"
                    "unanswered_answers,total_time_seconds,"
                    "status,created_at"
                )
                .eq("user_id", user_id)
                .in_("mock_test_id", academic_test_ids)
                .order("created_at", desc=True)
                .limit(20)
                .execute()
            )

            academic_mock_attempts = academic_response.data or []

    except Exception as exc:
        print(
            "ACADEMIC MOCK DASHBOARD WARNING:",
            repr(exc),
            flush=True,
        )

    # ---------------------------------------------------------
    # FINAL RESPONSE
    # ---------------------------------------------------------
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
        "academic_mock_attempts": academic_mock_attempts,
    }


@router.get("/academic-mocks")
def get_academic_mock_results(user=Depends(get_current_user)):
    """
    Return General Academic Mock attempts for the logged-in user.

    This endpoint is intentionally isolated from the main dashboard
    so an Academic Mock query cannot break the rest of the dashboard.
    """
    user_id = user["id"]

    try:
        # Get the user's mock attempts using only columns that are
        # already written by the mock submission endpoints.
        attempts_response = (
            supabase
            .table("mock_test_attempts")
            .select(
                "id,mock_test_id,user_id,score,total_questions,"
                "correct_answers,incorrect_answers,"
                "unanswered_answers,total_time_seconds,"
                "created_at,completed_at,status"
            )
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        )

        all_attempts = attempts_response.data or []

        if not all_attempts:
            return {"academic_mock_attempts": []}

        # Determine which mock tests are General Academic.
        mock_ids = list({
            row.get("mock_test_id")
            for row in all_attempts
            if row.get("mock_test_id")
        })

        if not mock_ids:
            return {"academic_mock_attempts": []}

        tests_response = (
            supabase
            .table("mock_tests")
            .select("id,test_type")
            .in_("id", mock_ids)
            .execute()
        )

        academic_ids = {
            row["id"]
            for row in (tests_response.data or [])
            if row.get("id")
            and row.get("test_type") == "general_academic"
        }

        academic_attempts = [
            attempt
            for attempt in all_attempts
            if attempt.get("mock_test_id") in academic_ids
        ]

        return {
            "academic_mock_attempts": academic_attempts[:20]
        }

    except Exception as exc:
        import traceback

        print(
            "ACADEMIC MOCK DASHBOARD ERROR:",
            repr(exc),
            flush=True,
        )
        traceback.print_exc()

        # Do not break the complete dashboard if Academic results
        # cannot currently be read.
        return {
            "academic_mock_attempts": [],
            "warning": "Academic mock results temporarily unavailable.",
        }

