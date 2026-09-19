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
  if (!svg || typeof svg !== "string") {
    return (
      <div
        className={
          size === "option"
            ? "flex h-[88px] w-[88px] shrink-0 items-center justify-center rounded-lg border-2 border-slate-500 bg-white"
            : "flex aspect-square w-full max-w-[104px] items-center justify-center rounded-lg border-2 border-slate-500 bg-white"
        }
      >
        <span className="text-xs text-slate-400">—</span>
      </div>
    );
  }

  let safeSvg = svg;

  // Expand SVG viewBox slightly to prevent clipping.
  const viewBoxMatch = svg.match(
    /viewBox=["']\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*["']/i
  );

  if (viewBoxMatch) {
    const x = Number(viewBoxMatch[1]);
    const y = Number(viewBoxMatch[2]);
    const w = Number(viewBoxMatch[3]);
    const h = Number(viewBoxMatch[4]);

    if (
      Number.isFinite(x) &&
      Number.isFinite(y) &&
      Number.isFinite(w) &&
      Number.isFinite(h)
    ) {
      const pad = Math.max(w, h) * 0.04;

      safeSvg = svg.replace(
        /viewBox=["'][^"']+["']/i,
        `viewBox="${x - pad} ${y - pad} ${w + pad * 2} ${h + pad * 2}"`
      );
    }
  }

  const sizeClass =
    size === "option"
      ? "h-[88px] w-[88px] sm:h-[96px] sm:w-[96px]"
      : "h-full w-full";

  return (
    <div
      className={`flex shrink-0 items-center justify-center overflow-hidden rounded-lg border-2 border-slate-500 bg-white ${sizeClass}`}
    >
      <div
        className="flex h-full w-full items-center justify-center [&>svg]:block [&>svg]:h-full [&>svg]:w-full"
        dangerouslySetInnerHTML={{ __html: safeSvg }}
      />
    </div>
  );
}

function FigureSequenceDisplay({ question }) {
  const raw = question?.question_data || {};
  const data =
    raw?.question_data ||
    raw?.data ||
    raw ||
    {};

  const observed =
    (Array.isArray(data.sequence) && data.sequence.length
      ? data.sequence
      : null) ||
    (Array.isArray(data.sequence_figures) && data.sequence_figures.length
      ? data.sequence_figures
      : null) ||
    (Array.isArray(data.observed_matrices) && data.observed_matrices.length
      ? data.observed_matrices
      : null) ||
    [];

  const figures = observed.filter(
    (x) => typeof x === "string" && x.trim().length > 0
  );

  if (figures.length < 4) {
    return (
      <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-600">
        Figure sequence data is unavailable.
      </div>
    );
  }

  return (
    <div className="w-full overflow-hidden">
      <div className="flex items-center justify-center gap-1.5 sm:gap-2">
        {figures.slice(0, 4).map((svg, index) => (
          <div
            key={index}
            className="flex min-w-0 flex-1 flex-col items-center gap-1"
          >
            <span className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
              {index + 1}
            </span>
            <FigureMatrix svg={svg} />
          </div>
        ))}

        <div className="shrink-0 px-0.5 text-lg font-bold text-slate-300">
          →
        </div>

        {[1, 2].map((index) => (
          <div
            key={`next-${index}`}
            className="flex min-w-0 flex-1 flex-col items-center gap-1"
          >
            <span className="text-[10px] font-semibold uppercase tracking-wide text-blue-500">
              ?
            </span>

            <div className="flex aspect-square w-full max-w-[104px] items-center justify-center rounded-lg border-2 border-dashed border-blue-300 bg-blue-50 sm:max-w-[112px]">
              <span className="text-3xl font-bold text-blue-500">?</span>
            </div>
          </div>
        ))}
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
    return <span className="text-sm text-slate-500">Invalid figure option</span>;
  }

  const svg =
    value.matrix_5 ||
    value.matrix5 ||
    value.first_matrix ||
    value;

  return (
    <div className="flex items-center justify-center">
      {svg && <FigureMatrix svg={svg} size="option" />}
    </div>
  );
}



function QuestionNavigator({
  total,
  currentIndex,
  onJump,
}) {
  if (!total) return null;

  return (
    
      <QuestionNavigator
        total={questions.length}
        currentIndex={currentIndex}
        onJump={jumpToQuestion}
      />

<div className="mb-3 rounded-xl border border-slate-200 bg-white px-3 py-2 shadow-sm">
      <div className="mb-2 flex items-center justify-between">
        <span className="text-xs font-bold uppercase tracking-wide text-slate-500">
          Questions
        </span>
        <span className="text-xs font-semibold text-slate-400">
          {currentIndex + 1} / {total}
        </span>
      </div>

      <div className="flex max-h-16 flex-wrap gap-1.5 overflow-y-auto">
        {Array.from({ length: total }, (_, index) => {
          const active = index === currentIndex;

          return (
            <button
              key={index}
              type="button"
              onClick={() => onJump(index)}
              className={`flex h-7 min-w-7 items-center justify-center rounded-md px-2 text-xs font-bold transition ${
                active
                  ? "bg-blue-600 text-white shadow-sm"
                  : "border border-slate-200 bg-slate-50 text-slate-600 hover:border-blue-300 hover:bg-blue-50"
              }`}
            >
              {index + 1}
            </button>
          );
        })}
      </div>
    </div>
  );
}

function FigurePredictionOptions({
  options,
  selected,
  onChoose,
  disabled,
}) {
  const frame5 = options?.frame5 || {};
  const frame6 = options?.frame6 || {};

  const renderOption = (frame, letter) => {
    const svg = frame?.[letter];
    const active = selected?.[letter === "A" ? "frame5" : "frame6"] === letter;

    return (
      <button
        key={letter}
        type="button"
        disabled={disabled}
        onClick={() =>
          onChoose(
            letter === "A" || letter === "B" || letter === "C"
              ? (frame === frame5 ? "frame5" : "frame6")
              : "frame5",
            letter
          )
        }
        className={`flex w-full items-center gap-1.5 rounded-lg border-2 p-1.5 transition ${
          active
            ? "border-blue-500 bg-blue-50"
            : "border-slate-200 bg-white hover:border-slate-400"
        } ${disabled ? "cursor-default" : ""}`}
      >
        <span
          className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-md text-xs font-bold ${
            active
              ? "bg-blue-600 text-white"
              : "bg-slate-100 text-slate-700"
          }`}
        >
          {letter}
        </span>

        <div className="flex flex-1 items-center justify-center">
          {svg ? (
            <FigureMatrix svg={svg} size="option" />
          ) : (
            <div className="flex h-[76px] w-[76px] items-center justify-center text-xs text-red-400">
              Missing
            </div>
          )}
        </div>
      </button>
    );
  };

  const renderColumn = (title, frame, frameKey) => (
    <div className="min-w-0 flex-1">
      <div className="mb-2 text-center text-sm font-bold text-slate-700">
        {title}
      </div>

      <div className="space-y-2">
        {["A", "B", "C"].map((letter) => {
          const svg = frame?.[letter];
          const active = selected?.[frameKey] === letter;

          return (
            <button
              key={letter}
              type="button"
              disabled={disabled}
              onClick={() => onChoose(frameKey, letter)}
              className={`flex w-full items-center gap-1.5 rounded-lg border-2 p-1.5 transition ${
                active
                  ? "border-blue-500 bg-blue-50"
                  : "border-slate-200 bg-white hover:border-slate-400"
              } ${disabled ? "cursor-default" : ""}`}
            >
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-md text-xs font-bold ${
                  active
                    ? "bg-blue-600 text-white"
                    : "bg-slate-100 text-slate-700"
                }`}
              >
                {letter}
              </span>

              <div className="flex flex-1 items-center justify-center overflow-hidden">
                {svg ? (
                  <FigureMatrix svg={svg} size="option" />
                ) : (
                  <span className="text-xs text-red-400">
                    Missing matrix
                  </span>
                )}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );

  return (
    <div className="grid grid-cols-2 gap-4">
      {renderColumn("Matrix 5", frame5, "frame5")}
      {renderColumn("Matrix 6", frame6, "frame6")}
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
  const [figureSelections, setFigureSelections] = useState({
    frame5: "",
    frame6: "",
  });
  const [results, setResults] = useState({});
  const [explanations, setExplanations] = useState({});

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [finishing, setFinishing] = useState(false);

  const [error, setError] = useState("");

  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [timeLeft, setTimeLeft] = useState(60);
  const [showTimeUp, setShowTimeUp] = useState(false);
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

    setTimeLeft(60);
    setShowTimeUp(false);
  setFigureSelections({ frame5: "", frame6: "" });

    const timer = setInterval(() => {
      setElapsedSeconds((value) => value + 1);

      setTimeLeft((value) => {
        if (value <= 1) {
          clearInterval(timer);
          setShowTimeUp(true);

          setTimeout(() => {
            submitAnswer(true);
          }, 700);

          return 0;
        }
        return value - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [loading, finished, currentIndex]);

  useEffect(() => {
    questionStartedAt.current = Date.now();
    setTimeLeft(60);
    setShowTimeUp(false);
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

  const jumpToQuestion = (index) => {
    if (index < 0 || index >= questions.length) return;

    setCurrentIndex(index);
    setSubmitted(false);
    setError("");
    setShowTimeUp(false);
    setTimeLeft(60);

    setFigureSelections({
      frame5: "",
      frame6: "",
    });
  };

  const chooseFigureAnswer = (frameKey, letter) => {
    if (submitted) return;

    setFigureSelections((prev) => ({
      ...prev,
      [frameKey]: letter,
    }));

    setError("");
  };

  async function submitAnswer(isTimeout = false) {
    if (!currentQuestion) return;

    const answer =
      selectedAnswers[currentQuestion.id] || "";

    if (!answer && !isTimeout) {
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
          <h1 className="text-xl font-bold text-red-600">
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
      {showTimeUp && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="mx-4 w-full max-w-md rounded-2xl bg-white p-8 text-center shadow-2xl">
            <h2 className="mb-3 text-4xl font-extrabold text-red-600">
              Time's Up!
            </h2>
            <p className="mb-6 text-slate-600">
              Your 60 seconds for this question have ended.
            </p>
            <button
              type="button"
              onClick={() => setShowTimeUp(false)}
              className="rounded-xl bg-slate-900 px-7 py-3 font-semibold text-white"
            >
              Continue
            </button>
          </div>
        </div>
      )}

      <div
        className={`fixed right-3 top-2 z-50 rounded-lg border px-3 py-1.5 text-base font-extrabold shadow-md ${
          timeLeft <= 10
            ? "border-red-300 bg-red-50 text-red-600 animate-pulse"
            : "border-slate-200 bg-white text-slate-800"
        }`}
      >
        {timeLeft}s
      </div>

      {/* Header */}
      <header className="sticky top-0 z-20 border-b bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-[1500px] items-center justify-between px-4 py-2 sm:px-6">

          <button
            onClick={() => router.push("/practice")}
            className="text-xl font-bold"
          >
            dMAT<span className="text-blue-600">.</span>
          </button>

          <div className="flex items-center gap-2">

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

      <div className="mx-auto max-w-[1500px] px-3 py-3 sm:px-5">

        {/* Progress */}
        <div className="mb-3">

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
        <div className="grid grid-cols-1 gap-4">

          <section className="rounded-2xl border border-slate-200 bg-white px-4 py-4 shadow-sm sm:px-5 sm:py-5">

            {/* Category */}
            <div className="mb-3 flex flex-wrap items-center gap-2">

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
            <div className="mb-3">
              <h1 className="text-lg font-bold leading-7 sm:text-xl">
                {currentQuestion.question_text}
              </h1>
            </div>

            {/* Visual */}
            <QuestionVisual
              question={currentQuestion}
            />

            {/* Options */}
            <div
              className={
                currentQuestion.category === "figure_sequence"
                  ? "mt-4 grid grid-cols-1 gap-3 md:grid-cols-2"
                  : "mt-5 space-y-3"
              }
            >

              {currentQuestion.category === "figure_sequence" ? (
  <FigurePredictionOptions
    options={currentQuestion.options || {}}
    selected={figureSelections}
    onChoose={chooseFigureAnswer}
    disabled={submitted}
  />
) : (
  optionEntries.map(([letter, value]) => {
    const selected = selectedAnswers[currentQuestion.id] === letter;

    return (
      <button
        key={letter}
        type="button"
        disabled={submitted}
        onClick={() => chooseAnswer(letter)}
        className={`flex w-full items-center gap-2 rounded-lg border-2 p-2 text-left transition ${
          selected
            ? "border-blue-500 bg-blue-50"
            : "border-slate-200 bg-white"
        } ${submitted ? "cursor-default" : ""}`}
      >
        <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-slate-100 text-sm font-bold text-slate-700">
          {letter}
        </div>

        <div className="flex min-h-10 flex-1 items-center">
          <OptionContent
            value={value}
            category={currentQuestion.category}
          />
        </div>
      </button>
    );
  })
)}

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
                    className="rounded-lg bg-blue-600 px-6 py-2.5 font-semibold text-white hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {submitting
                      ? "Checking..."
                      : "Submit Answer"}
                  </button>
                ) : currentIndex <
                  questions.length - 1 ? (
                  <button
                    onClick={goNext}
                    className="rounded-lg bg-blue-600 px-6 py-2.5 font-semibold text-white hover:bg-blue-500"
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
          

        </div>

      </div>

    </main>
  );
}
