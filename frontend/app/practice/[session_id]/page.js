"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";

import { apiRequest } from "@/lib/api";

function formatTime(seconds) {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;

  return `${String(mins).padStart(2, "0")}:${String(secs).padStart(
    2,
    "0"
  )}`;
}

function getOptionEntries(options) {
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
    value.trim().startsWith("<svg")
  );
}

function renderGrid(grid) {
  if (!Array.isArray(grid) || !grid.length) return null;

  return (
    <div
      className="grid w-fit overflow-hidden rounded-xl border-2 border-slate-300 bg-white"
      style={{
        gridTemplateColumns: `repeat(${grid[0]?.length || 1}, minmax(52px, 1fr))`,
      }}
    >
      {grid.flatMap((row, rowIndex) =>
        row.map((cell, colIndex) => (
          <div
            key={`${rowIndex}-${colIndex}`}
            className={`flex h-14 w-14 items-center justify-center border border-slate-200 text-lg font-bold ${
              cell === "?"
                ? "bg-blue-50 text-blue-600"
                : "bg-white text-slate-800"
            }`}
          >
            {cell}
          </div>
        ))
      )}
    </div>
  );
}

function SvgVisual({ svg, className = "h-full w-full" }) {
  if (!isSvg(svg)) return null;

  return (
    <div
      className={className}
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}

function FigureMatrix({ svg, size = "normal" }) {
  if (!isSvg(svg)) {
    return (
      <div className="flex h-full w-full items-center justify-center text-sm text-slate-400">
        Invalid figure
      </div>
    );
  }

  const dimensions =
    size === "option"
      ? "h-40 w-40 sm:h-44 sm:w-44"
      : "h-48 w-48 sm:h-56 sm:w-56";

  return (
    <div
      className={`${dimensions} overflow-hidden rounded-xl border-2 border-slate-200 bg-white p-1 shadow-sm`}
    >
      <SvgVisual svg={svg} />
    </div>
  );
}

function FigureSequenceDisplay({ question }) {
  const data = question?.question_data || {};
  const observed = Array.isArray(data.observed_matrices)
    ? data.observed_matrices
    : [];

  if (observed.length === 0) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-600">
        Figure sequence data is unavailable.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-center gap-3">
        {observed.map((svg, index) => (
          <div key={index} className="flex flex-col items-center gap-2">
            <span className="text-xs font-semibold uppercase tracking-wide text-slate-400">
              Matrix {index + 1}
            </span>
            <FigureMatrix svg={svg} />
          </div>
        ))}

        <div className="flex items-center px-1 text-2xl font-bold text-slate-300">
          →
        </div>

        <div className="flex flex-col items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-blue-500">
            Next
          </span>

          <div className="flex h-48 w-48 items-center justify-center rounded-xl border-2 border-dashed border-blue-300 bg-blue-50 sm:h-56 sm:w-56">
            <span className="text-5xl font-bold text-blue-500">?</span>
          </div>
        </div>

        <div className="flex flex-col items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-blue-500">
            Next
          </span>

          <div className="flex h-48 w-48 items-center justify-center rounded-xl border-2 border-dashed border-blue-300 bg-blue-50 sm:h-56 sm:w-56">
            <span className="text-5xl font-bold text-blue-500">?</span>
          </div>
        </div>
      </div>
    </div>
  );
}

function EquationDisplay({ data }) {
  const equations = Array.isArray(data?.equations)
    ? data.equations
    : [];

  if (!equations.length) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-600">
        Equation data is unavailable.
      </div>
    );
  }

  return (
    <div className="my-6 flex justify-center">
      <div className="w-full max-w-2xl rounded-2xl border-2 border-slate-200 bg-slate-50 p-6 shadow-sm">
        <div className="space-y-4 text-center">
          {equations.map((equation, index) => (
            <div
              key={index}
              className="rounded-xl border border-slate-200 bg-white px-5 py-4 font-mono text-xl font-semibold tracking-wide text-slate-800 shadow-sm sm:text-2xl"
            >
              {equation}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function QuestionVisual({ question }) {
  const data = question?.question_data || {};
  const category = question?.category;

  if (category === "figure_sequence") {
    return <FigureSequenceDisplay question={question} />;
  }

  if (category === "mathematical_equation") {
    return <EquationDisplay data={data} />;
  }

  if (category === "latin_square") {
    const grid =
      data.grid ||
      data.original_grid ||
      data.question_grid;

    return (
      <div className="flex justify-center">
        {renderGrid(grid)}
      </div>
    );
  }

  return null;
}

function EquationOption({ value }) {
  if (!value || typeof value !== "object") {
    return <span>{String(value ?? "")}</span>;
  }

  return (
    <div className="flex flex-wrap gap-x-5 gap-y-1 font-mono text-sm sm:text-base">
      {Object.entries(value).map(([variable, number]) => (
        <span key={variable}>
          <strong>{variable}</strong> = {number}
        </span>
      ))}
    </div>
  );
}

function FigureOption({ value }) {
  if (!value || typeof value !== "object") {
    return (
      <span className="text-sm text-slate-500">
        Invalid figure option
      </span>
    );
  }

  const matrix5 =
    value.matrix_5 ||
    value.matrix5 ||
    value.first_matrix;

  const matrix6 =
    value.matrix_6 ||
    value.matrix6 ||
    value.second_matrix;

  return (
    <div className="flex flex-wrap items-center gap-3">
      {matrix5 && <FigureMatrix svg={matrix5} size="option" />}

      <span className="text-xl font-bold text-slate-300">
        →
      </span>

      {matrix6 && <FigureMatrix svg={matrix6} size="option" />}
    </div>
  );
}

function OptionContent({ value, category }) {
  if (category === "figure_sequence") {
    return <FigureOption value={value} />;
  }

  if (category === "mathematical_equation") {
    return <EquationOption value={value} />;
  }

  if (isSvg(value)) {
    return <SvgVisual svg={value} className="h-32 w-32" />;
  }

  if (Array.isArray(value)) {
    return (
      <div className="flex flex-wrap gap-2">
        {value.map((item, index) => (
          <span
            key={index}
            className="rounded-lg bg-slate-100 px-3 py-1 text-sm"
          >
            {String(item)}
          </span>
        ))}
      </div>
    );
  }

  if (value && typeof value === "object") {
    return (
      <pre className="whitespace-pre-wrap text-sm text-slate-700">
        {JSON.stringify(value, null, 2)}
      </pre>
    );
  }

  return (
    <span className="text-base leading-6">
      {String(value ?? "")}
    </span>
  );
}

export default function PracticeSessionPage() {
  const params = useParams();
  const router = useRouter();

  const sessionId = params.session_id;

  const [session, setSession] = useState(null);
  const [questions, setQuestions] = useState([]);

  const [currentIndex, setCurrentIndex] = useState(0);

  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [results, setResults] = useState({});
  const [explanations, setExplanations] = useState({});

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [finishing, setFinishing] = useState(false);

  const [error, setError] = useState("");

  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const questionStartedAt = useRef(0);

  const [finished, setFinished] = useState(false);

  useEffect(() => {
    if (!sessionId) return;

    async function loadSession() {
      setLoading(true);
      setError("");

      try {
        const data = await apiRequest(
          `/api/practice/${sessionId}`
        );

        setSession(data.session);
        setQuestions(data.questions || []);

        const index =
          data.session?.current_index || 0;

        setCurrentIndex(
          Math.min(
            index,
            Math.max((data.questions || []).length - 1, 0)
          )
        );
      } catch (err) {
        setError(
          err.message ||
            "Unable to load this practice session."
        );
      } finally {
        setLoading(false);
      }
    }

    loadSession();
  }, [sessionId]);

  useEffect(() => {
    if (loading || finished) return;

    const timer = setInterval(() => {
      setElapsedSeconds((value) => value + 1);
    }, 1000);

    return () => clearInterval(timer);
  }, [loading, finished]);

  useEffect(() => {
    questionStartedAt.current = Date.now();
  }, [currentIndex]);

  const currentQuestion = questions[currentIndex];

  const optionEntries = useMemo(
    () =>
      getOptionEntries(
        currentQuestion?.options
      ),
    [currentQuestion]
  );

  const answeredCount = Object.keys(results).length;

  const correctCount = Object.values(results).filter(
    (value) => value === true
  ).length;

  const accuracy =
    answeredCount > 0
      ? Math.round(
          (correctCount / answeredCount) * 100
        )
      : 0;

  async function submitAnswer() {
    if (!currentQuestion) return;

    const answer =
      selectedAnswers[currentQuestion.id];

    if (!answer) {
      setError("Please select an answer first.");
      return;
    }

    setSubmitting(true);
    setError("");

    try {
      const timeSpent = Math.max(
        1,
        Math.round(
          (Date.now() - questionStartedAt.current) / 1000
        )
      );

      const result = await apiRequest(
        `/api/practice/${sessionId}/answer`,
        {
          method: "POST",
          body: JSON.stringify({
            question_id: currentQuestion.id,
            answer,
            time_spent_seconds: timeSpent,
          }),
        }
      );

      setResults((previous) => ({
        ...previous,
        [currentQuestion.id]: result.correct,
      }));

      setExplanations((previous) => ({
        ...previous,
        [currentQuestion.id]:
          result.explanation || "",
      }));
    } catch (err) {
      setError(
        err.message ||
          "Unable to submit your answer."
      );
    } finally {
      setSubmitting(false);
    }
  }

  function goNext() {
    if (currentIndex < questions.length - 1) {
      setCurrentIndex((index) => index + 1);
      setError("");
    }
  }

  function goPrevious() {
    if (currentIndex > 0) {
      setCurrentIndex((index) => index - 1);
      setError("");
    }
  }

  async function finishPractice() {
    if (finishing || finished) return;

    setFinishing(true);
    setError("");

    try {
      await apiRequest(
        `/api/practice/${sessionId}/finish`,
        {
          method: "POST",
        }
      );

      setFinished(true);
    } catch (err) {
      setError(
        err.message ||
          "Unable to finish practice."
      );
    } finally {
      setFinishing(false);
    }
  }

  function chooseAnswer(letter) {
    if (!currentQuestion) return;

    const alreadyAnswered =
      results[currentQuestion.id] !== undefined;

    if (alreadyAnswered) return;

    setSelectedAnswers((previous) => ({
      ...previous,
      [currentQuestion.id]: letter,
    }));

    setError("");
  }

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="text-center">
          <div className="mx-auto mb-4 h-10 w-10 animate-spin rounded-full border-4 border-slate-200 border-t-blue-600" />
          <p className="text-slate-500">
            Loading practice...
          </p>
        </div>
      </main>
    );
  }

  if (error && !session) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
        <div className="max-w-lg rounded-2xl border border-red-200 bg-white p-8 text-center shadow-sm">
          <h1 className="text-2xl font-bold text-red-600">
            Unable to load practice
          </h1>

          <p className="mt-3 text-slate-600">
            {error}
          </p>

          <button
            onClick={() => router.push("/practice")}
            className="mt-6 rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-500"
          >
            Back to Practice
          </button>
        </div>
      </main>
    );
  }

  if (finished) {
    return (
      <main className="min-h-screen bg-slate-50 px-6 py-12">
        <div className="mx-auto max-w-4xl">

          <div className="mb-8 text-center">
            <p className="text-sm font-semibold uppercase tracking-wider text-blue-600">
              Practice Complete
            </p>

            <h1 className="mt-2 text-4xl font-bold">
              Nice work!
            </h1>

            <p className="mt-3 text-slate-500">
              Here&apos;s your session summary.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-4">

            <div className="rounded-2xl border bg-white p-6 text-center">
              <p className="text-sm text-slate-500">
                Questions
              </p>
              <p className="mt-2 text-3xl font-bold">
                {questions.length}
              </p>
            </div>

            <div className="rounded-2xl border bg-white p-6 text-center">
              <p className="text-sm text-slate-500">
                Answered
              </p>
              <p className="mt-2 text-3xl font-bold">
                {answeredCount}
              </p>
            </div>

            <div className="rounded-2xl border bg-white p-6 text-center">
              <p className="text-sm text-slate-500">
                Correct
              </p>
              <p className="mt-2 text-3xl font-bold text-green-600">
                {correctCount}
              </p>
            </div>

            <div className="rounded-2xl border bg-white p-6 text-center">
              <p className="text-sm text-slate-500">
                Accuracy
              </p>
              <p className="mt-2 text-3xl font-bold text-blue-600">
                {accuracy}%
              </p>
            </div>

          </div>

          <div className="mt-8 flex justify-center gap-3">
            <button
              onClick={() => router.push("/practice")}
              className="rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-500"
            >
              Practice Again
            </button>

            <button
              onClick={() => router.push("/dashboard")}
              className="rounded-xl border border-slate-300 bg-white px-6 py-3 font-semibold hover:bg-slate-50"
            >
              Dashboard
            </button>
          </div>

        </div>
      </main>
    );
  }

  if (!currentQuestion) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <p className="text-slate-500">
          No questions are available for this session.
        </p>
      </main>
    );
  }

  const selected =
    selectedAnswers[currentQuestion.id];

  const submitted =
    results[currentQuestion.id] !== undefined;

  const currentResult =
    results[currentQuestion.id];

  const categoryLabel = {
    figure_sequence: "Figure Sequences",
    mathematical_equation: "Mathematical Equations",
    latin_square: "Latin Squares",
    general_academic: "General Academic",
  }[currentQuestion.category];

  return (
    <main className="min-h-screen bg-slate-50 text-slate-900">

      {/* Header */}
      <header className="sticky top-0 z-20 border-b bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6">

          <button
            onClick={() => router.push("/practice")}
            className="text-xl font-bold"
          >
            dMAT<span className="text-blue-600">.</span>
          </button>

          <div className="flex items-center gap-4">

            <div className="hidden text-right sm:block">
              <p className="text-xs text-slate-500">
                Practice time
              </p>

              <p className="font-mono font-bold">
                {formatTime(elapsedSeconds)}
              </p>
            </div>

            <button
              onClick={finishPractice}
              disabled={finishing}
              className="rounded-lg border border-red-200 px-4 py-2 text-sm font-semibold text-red-600 hover:bg-red-50 disabled:opacity-50"
            >
              {finishing
                ? "Finishing..."
                : "Finish"}
            </button>

          </div>

        </div>
      </header>

      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">

        {/* Progress */}
        <div className="mb-6">

          <div className="mb-2 flex items-center justify-between text-sm">
            <span className="font-semibold">
              Question {currentIndex + 1} of{" "}
              {questions.length}
            </span>

            <span className="text-slate-500">
              {answeredCount}/{questions.length} answered
            </span>
          </div>

          <div className="h-2 overflow-hidden rounded-full bg-slate-200">
            <div
              className="h-full rounded-full bg-blue-600 transition-all"
              style={{
                width: `${
                  ((currentIndex + 1) /
                    questions.length) *
                  100
                }%`,
              }}
            />
          </div>

        </div>

        {/* Main layout */}
        <div className="grid gap-6 lg:grid-cols-[1fr_280px]">

          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">

            {/* Category */}
            <div className="mb-6 flex flex-wrap items-center gap-2">

              <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-700">
                {categoryLabel}
              </span>

              {currentQuestion.difficulty && (
                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold capitalize text-slate-600">
                  {currentQuestion.difficulty}
                </span>
              )}

              {currentQuestion.subtopic && (
                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-500">
                  {currentQuestion.subtopic}
                </span>
              )}

            </div>

            {/* Question text */}
            <div className="mb-8">
              <h1 className="text-xl font-bold leading-8 sm:text-2xl">
                {currentQuestion.question_text}
              </h1>
            </div>

            {/* Visual */}
            <QuestionVisual
              question={currentQuestion}
            />

            {/* Options */}
            <div className="mt-8 space-y-3">

              {optionEntries.map(([letter, value]) => {

                const isSelected =
                  selected === letter;

                let className =
                  "border-slate-200 bg-white hover:border-blue-300 hover:bg-blue-50";

                if (isSelected && !submitted) {
                  className =
                    "border-blue-500 bg-blue-50 ring-2 ring-blue-100";
                }

                if (submitted) {
                  if (
                    isSelected &&
                    currentResult === true
                  ) {
                    className =
                      "border-green-500 bg-green-50";
                  } else if (
                    isSelected &&
                    currentResult === false
                  ) {
                    className =
                      "border-red-500 bg-red-50";
                  }
                }

                return (
                  <button
                    key={letter}
                    disabled={submitted}
                    onClick={() =>
                      chooseAnswer(letter)
                    }
                    className={`flex w-full items-center gap-4 rounded-xl border-2 p-4 text-left transition ${className} ${
                      submitted
                        ? "cursor-default"
                        : ""
                    }`}
                  >

                    <div
                      className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border font-bold ${
                        isSelected
                          ? "border-blue-600 bg-blue-600 text-white"
                          : "border-slate-300 bg-slate-50 text-slate-700"
                      }`}
                    >
                      {letter}
                    </div>

                    <div className="flex min-h-10 flex-1 items-center">
                      <OptionContent value={value} category={currentQuestion.category} />
                    </div>

                  </button>
                );
              })}

            </div>

            {/* Feedback */}
            {submitted && (
              <div
                className={`mt-6 rounded-xl border p-5 ${
                  currentResult
                    ? "border-green-200 bg-green-50"
                    : "border-red-200 bg-red-50"
                }`}
              >

                <div className="flex items-center gap-3">

                  <div
                    className={`flex h-9 w-9 items-center justify-center rounded-full font-bold ${
                      currentResult
                        ? "bg-green-600 text-white"
                        : "bg-red-600 text-white"
                    }`}
                  >
                    {currentResult ? "✓" : "×"}
                  </div>

                  <div>
                    <p
                      className={`font-bold ${
                        currentResult
                          ? "text-green-700"
                          : "text-red-700"
                      }`}
                    >
                      {currentResult
                        ? "Correct!"
                        : "Incorrect"}
                    </p>

                    <p className="text-sm text-slate-600">
                      Your answer:{" "}
                      <strong>{selected}</strong>
                    </p>
                  </div>

                </div>

                {explanations[
                  currentQuestion.id
                ] && (
                  <div className="mt-4 border-t border-slate-200 pt-4">
                    <p className="text-sm font-semibold">
                      Explanation
                    </p>

                    <p className="mt-2 text-sm leading-6 text-slate-600">
                      {
                        explanations[
                          currentQuestion.id
                        ]
                      }
                    </p>
                  </div>
                )}

              </div>
            )}

            {/* Error */}
            {error && (
              <div className="mt-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                {error}
              </div>
            )}

            {/* Controls */}
            <div className="mt-8 flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">

              <button
                onClick={goPrevious}
                disabled={currentIndex === 0}
                className="rounded-xl border border-slate-300 bg-white px-6 py-3 font-semibold hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
              >
                ← Previous
              </button>

              <div className="flex gap-3">

                {!submitted ? (
                  <button
                    onClick={submitAnswer}
                    disabled={
                      submitting ||
                      !selected
                    }
                    className="rounded-xl bg-blue-600 px-7 py-3 font-semibold text-white hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {submitting
                      ? "Checking..."
                      : "Submit Answer"}
                  </button>
                ) : currentIndex <
                  questions.length - 1 ? (
                  <button
                    onClick={goNext}
                    className="rounded-xl bg-blue-600 px-7 py-3 font-semibold text-white hover:bg-blue-500"
                  >
                    Next Question →
                  </button>
                ) : (
                  <button
                    onClick={finishPractice}
                    disabled={finishing}
                    className="rounded-xl bg-green-600 px-7 py-3 font-semibold text-white hover:bg-green-500 disabled:opacity-50"
                  >
                    {finishing
                      ? "Finishing..."
                      : "Finish Practice"}
                  </button>
                )}

              </div>

            </div>

          </section>

          {/* Question navigator */}
          <aside className="h-fit rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:sticky lg:top-24">

            <div className="mb-4">
              <h2 className="font-bold">
                Questions
              </h2>

              <p className="mt-1 text-xs text-slate-500">
                Click a number to review.
              </p>
            </div>

            <div className="grid grid-cols-5 gap-2">

              {questions.map((question, index) => {

                const answered =
                  results[question.id] !==
                  undefined;

                const isCurrent =
                  index === currentIndex;

                let style =
                  "border-slate-200 bg-white text-slate-700";

                if (answered) {
                  style =
                    results[question.id]
                      ? "border-green-500 bg-green-50 text-green-700"
                      : "border-red-500 bg-red-50 text-red-700";
                }

                if (isCurrent) {
                  style =
                    "border-blue-600 bg-blue-600 text-white";
                }

                return (
                  <button
                    key={question.id}
                    onClick={() => {
                      setCurrentIndex(index);
                      setError("");
                    }}
                    className={`flex h-10 items-center justify-center rounded-lg border text-sm font-bold ${style}`}
                  >
                    {index + 1}
                  </button>
                );
              })}

            </div>

            <div className="mt-5 space-y-2 border-t pt-4 text-xs text-slate-500">

              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-sm bg-green-100 border border-green-500" />
                Correct
              </div>

              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-sm bg-red-100 border border-red-500" />
                Incorrect
              </div>

              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-sm bg-blue-600" />
                Current
              </div>

            </div>

          </aside>

        </div>

      </div>

    </main>
  );
}
