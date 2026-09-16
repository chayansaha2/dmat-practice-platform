"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { apiRequest } from "@/lib/api";

const TOTAL_QUESTIONS = 60;
const DURATION_SECONDS = 90 * 60;

function formatTime(seconds) {
  const total = Math.max(0, Number(seconds) || 0);
  const mins = Math.floor(total / 60);
  const secs = total % 60;

  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
}

function optionEntries(options) {
  if (!options) return [];

  if (Array.isArray(options)) {
    return options.map((value, index) => [
      String.fromCharCode(65 + index),
      value,
    ]);
  }

  return Object.entries(options);
}

function isSvg(value) {
  return (
    typeof value === "string" &&
    value.trim().toLowerCase().startsWith("<svg")
  );
}

function OptionContent({ value }) {
  if (isSvg(value)) {
    return (
      <div
        className="max-h-48 max-w-full overflow-hidden"
        dangerouslySetInnerHTML={{
          __html: value,
        }}
      />
    );
  }

  if (
    value &&
    typeof value === "object" &&
    isSvg(value.svg)
  ) {
    return (
      <div
        className="max-h-48 max-w-full overflow-hidden"
        dangerouslySetInnerHTML={{
          __html: value.svg,
        }}
      />
    );
  }

  return (
    <span className="whitespace-pre-wrap text-sm leading-6 text-slate-800">
      {String(value ?? "")}
    </span>
  );
}

export default function GeneralAcademicMockPage() {
  const router = useRouter();

  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const [mock, setMock] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [current, setCurrent] = useState(0);
  const [answers, setAnswers] = useState({});
  const [remaining, setRemaining] = useState(
    DURATION_SECONDS
  );

  const startedAtRef = useRef(null);
  const submittedRef = useRef(false);

  const currentQuestion =
    questions[current] || null;

  const answeredCount = useMemo(
    () =>
      questions.filter(
        (question) =>
          answers[question.id] !== undefined
      ).length,
    [questions, answers]
  );

  async function startMock() {
    setStarting(true);
    setError("");

    try {
      const data = await apiRequest(
        "/api/academic-mock/start",
        {
          method: "POST",
          body: JSON.stringify({
            difficulty: null,
          }),
        }
      );

      setMock(data);
      setQuestions(data.questions || []);
      setCurrent(0);
      setAnswers({});
      setRemaining(
        Number(data.total_duration_minutes || 90) * 60
      );

      startedAtRef.current = Date.now();
    } catch (err) {
      console.error(
        "General Academic mock start failed:",
        err
      );

      setError(
        err?.message ||
          "Unable to start General Academic Mock."
      );
    } finally {
      setStarting(false);
      setLoading(false);
    }
  }

  async function submitMock(autoSubmit = false) {
    if (
      submittedRef.current ||
      submitting ||
      !mock ||
      !questions.length
    ) {
      return;
    }

    if (!autoSubmit) {
      const confirmed = window.confirm(
        `You answered ${answeredCount} of ${questions.length} questions. Finish the General Academic Mock?`
      );

      if (!confirmed) return;
    }

    submittedRef.current = true;
    setSubmitting(true);
    setError("");

    const elapsed = startedAtRef.current
      ? Math.floor(
          (Date.now() - startedAtRef.current) / 1000
        )
      : 0;

    const totalTime = Math.min(
      Math.max(elapsed, 0),
      DURATION_SECONDS
    );

    try {
      const data = await apiRequest(
        "/api/academic-mock/submit",
        {
          method: "POST",
          body: JSON.stringify({
            mock_id: mock.mock_test.id,
            total_time_seconds: totalTime,
            answers: questions.map((question) => ({
              question_id: question.id,
              selected_answer:
                answers[question.id] ?? null,
              time_spent_seconds: 0,
            })),
          }),
        }
      );

      localStorage.setItem(
        "dmat_last_academic_mock_result",
        JSON.stringify(data)
      );

      router.push("/mock/academic/results");
    } catch (err) {
      submittedRef.current = false;

      console.error(
        "General Academic mock submission failed:",
        err
      );

      setError(
        err?.message ||
          "Failed to submit General Academic Mock."
      );

      setSubmitting(false);
    }
  }

  useEffect(() => {
    const timer = setTimeout(() => {
      startMock();
    }, 0);

    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (
      !mock ||
      submitting ||
      submittedRef.current
    ) {
      return undefined;
    }

    const timer = setInterval(() => {
      setRemaining((value) => {
        if (value <= 1) {
          clearInterval(timer);

          setTimeout(() => {
            submitMock(true);
          }, 0);

          return 0;
        }

        return value - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [mock, submitting]); // eslint-disable-line react-hooks/exhaustive-deps

  function chooseAnswer(letter) {
    if (!currentQuestion || submitting) return;

    setAnswers((previous) => ({
      ...previous,
      [currentQuestion.id]: letter,
    }));
  }

  function goToQuestion(index) {
    if (
      index >= 0 &&
      index < questions.length
    ) {
      setCurrent(index);
      window.scrollTo({
        top: 0,
        behavior: "smooth",
      });
    }
  }

  if (loading || starting) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="text-center">
          <div className="text-xl font-bold text-slate-900">
            Preparing General Academic Mock...
          </div>
          <p className="mt-2 text-sm text-slate-500">
            Loading verified questions.
          </p>
        </div>
      </main>
    );
  }

  if (error && !mock) {
    return (
      <main className="min-h-screen bg-slate-50 px-6 py-12">
        <div className="mx-auto max-w-2xl rounded-2xl border border-red-200 bg-white p-8 text-center">
          <h1 className="text-2xl font-bold text-slate-900">
            Unable to start mock
          </h1>

          <p className="mt-3 text-red-600">
            {error}
          </p>

          <button
            onClick={startMock}
            className="mt-6 rounded-xl bg-slate-900 px-6 py-3 font-semibold text-white"
          >
            Try Again
          </button>
        </div>
      </main>
    );
  }

  if (!currentQuestion) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <p className="text-slate-500">
          No questions are available.
        </p>
      </main>
    );
  }

  const selected =
    answers[currentQuestion.id];

  const entries = optionEntries(
    currentQuestion.question?.options
  );

  const progressPercent =
    questions.length
      ? ((current + 1) / questions.length) * 100
      : 0;

  const timerWarning =
    remaining <= 10 * 60;

  return (
    <main className="min-h-screen bg-slate-50">
      <div className="sticky top-0 z-30 border-b bg-white shadow-sm">
        <div className="mx-auto max-w-6xl px-4 py-3 sm:px-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-600">
                General Academic
              </p>

              <h1 className="text-lg font-bold text-slate-900">
                General Academic Mock
              </h1>
            </div>

            <div
              className={`rounded-xl border px-5 py-2 text-center ${
                timerWarning
                  ? "border-red-300 bg-red-50 text-red-700"
                  : "border-slate-200 bg-slate-50 text-slate-900"
              }`}
            >
              <p className="text-[10px] font-bold uppercase tracking-wider">
                Time remaining
              </p>

              <p className="text-xl font-bold tabular-nums">
                {formatTime(remaining)}
              </p>
            </div>
          </div>

          <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-blue-600 transition-all"
              style={{
                width: `${progressPercent}%`,
              }}
            />
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        {error && (
          <div className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-[1fr_250px]">
          <section className="rounded-2xl border bg-white p-6 shadow-sm sm:p-8">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-blue-600">
                  Question {current + 1} of {questions.length}
                </p>

                <p className="mt-1 text-xs uppercase tracking-wider text-slate-400">
                  {currentQuestion.question?.difficulty || "Mixed"}
                  {" · "}
                  {currentQuestion.question?.subtopic || "General Academic"}
                </p>
              </div>

              <div className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-600">
                {answeredCount} answered
              </div>
            </div>

            <div className="mt-8">
              <h2 className="text-xl font-semibold leading-8 text-slate-950 sm:text-2xl">
                {currentQuestion.question?.question_text}
              </h2>

              {currentQuestion.question?.question_data && (
                <div className="mt-6 overflow-x-auto rounded-xl border bg-slate-50 p-4">
                  <pre className="whitespace-pre-wrap text-sm leading-6 text-slate-700">
                    {typeof currentQuestion.question.question_data ===
                    "string"
                      ? currentQuestion.question.question_data
                      : JSON.stringify(
                          currentQuestion.question.question_data,
                          null,
                          2
                        )}
                  </pre>
                </div>
              )}
            </div>

            <div className="mt-8 space-y-3">
              {entries.map(([letter, value]) => {
                const isSelected =
                  selected === letter;

                return (
                  <button
                    key={letter}
                    type="button"
                    onClick={() =>
                      chooseAnswer(letter)
                    }
                    className={`flex w-full items-start gap-4 rounded-xl border-2 p-4 text-left transition ${
                      isSelected
                        ? "border-blue-600 bg-blue-50"
                        : "border-slate-200 bg-white hover:border-slate-400"
                    }`}
                  >
                    <span
                      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border font-bold ${
                        isSelected
                          ? "border-blue-600 bg-blue-600 text-white"
                          : "border-slate-300 bg-slate-50 text-slate-700"
                      }`}
                    >
                      {letter}
                    </span>

                    <span className="flex min-h-9 flex-1 items-center">
                      <OptionContent value={value} />
                    </span>
                  </button>
                );
              })}
            </div>

            <div className="mt-8 flex flex-wrap justify-between gap-3">
              <button
                type="button"
                disabled={current === 0}
                onClick={() =>
                  goToQuestion(current - 1)
                }
                className="rounded-xl border border-slate-300 px-5 py-3 font-semibold text-slate-700 disabled:cursor-not-allowed disabled:opacity-40"
              >
                ← Previous
              </button>

              {current < questions.length - 1 ? (
                <button
                  type="button"
                  onClick={() =>
                    goToQuestion(current + 1)
                  }
                  className="rounded-xl bg-slate-900 px-6 py-3 font-semibold text-white hover:bg-slate-700"
                >
                  Next →
                </button>
              ) : (
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() =>
                    submitMock(false)
                  }
                  className="rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                >
                  {submitting
                    ? "Submitting..."
                    : "Finish Mock"}
                </button>
              )}
            </div>
          </section>

          <aside className="h-fit rounded-2xl border bg-white p-5 shadow-sm lg:sticky lg:top-28">
            <h3 className="font-bold text-slate-900">
              Question Navigator
            </h3>

            <p className="mt-1 text-xs text-slate-500">
              Click a number to jump to a question.
            </p>

            <div className="mt-5 grid grid-cols-5 gap-2">
              {questions.map((question, index) => {
                const answered =
                  answers[question.id] !==
                  undefined;

                const active =
                  index === current;

                return (
                  <button
                    key={question.id}
                    type="button"
                    onClick={() =>
                      goToQuestion(index)
                    }
                    className={`h-9 rounded-lg text-xs font-bold ${
                      active
                        ? "bg-blue-600 text-white"
                        : answered
                          ? "bg-blue-100 text-blue-700"
                          : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                    }`}
                  >
                    {index + 1}
                  </button>
                );
              })}
            </div>

            <div className="mt-6 border-t pt-5 text-sm">
              <div className="flex justify-between">
                <span className="text-slate-500">
                  Answered
                </span>
                <strong>
                  {answeredCount}/{questions.length}
                </strong>
              </div>

              <div className="mt-2 flex justify-between">
                <span className="text-slate-500">
                  Remaining
                </span>
                <strong>
                  {questions.length - answeredCount}
                </strong>
              </div>
            </div>

            <button
              type="button"
              disabled={submitting}
              onClick={() =>
                submitMock(false)
              }
              className="mt-6 w-full rounded-xl bg-slate-900 px-4 py-3 font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
            >
              {submitting
                ? "Submitting..."
                : "Finish Mock"}
            </button>
          </aside>
        </div>
      </div>
    </main>
  );
}
