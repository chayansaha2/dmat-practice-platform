"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { supabase } from "@/lib/supabase";
import { apiRequest } from "@/lib/api";

const SECTIONS = [
  {
    category: "figure_sequence",
    title: "Figure Sequences",
    count: 20,
    minutes: 25,
  },
  {
    category: "mathematical_equation",
    title: "Mathematical Equations",
    count: 20,
    minutes: 25,
  },
  {
    category: "latin_square",
    title: "Latin Squares",
    count: 20,
    minutes: 25,
  },
];

function SvgFigure({ figure }) {
  if (!figure) return null;

  const x = Number(figure.x ?? 2);
  const y = Number(figure.y ?? 2);
  const shape = figure.shape ?? "square";
  const rotation = Number(figure.rotation ?? 0);
  const colour = figure.colour ?? "black";

  const cx = 50 + x * 22;
  const cy = 50 + y * 22;

  if (shape === "circle") {
    return (
      <circle
        cx={cx}
        cy={cy}
        r="10"
        fill={colour}
        transform={`rotate(${rotation} ${cx} ${cy})`}
      />
    );
  }

  if (shape === "triangle") {
    const points = `${cx},${cy - 12} ${cx - 11},${cy + 10} ${cx + 11},${cy + 10}`;

    return (
      <polygon
        points={points}
        fill={colour}
        transform={`rotate(${rotation} ${cx} ${cy})`}
      />
    );
  }

  if (shape === "diamond") {
    const points = `${cx},${cy - 12} ${cx + 12},${cy} ${cx},${cy + 12} ${cx - 12},${cy}`;

    return (
      <polygon
        points={points}
        fill={colour}
        transform={`rotate(${rotation} ${cx} ${cy})`}
      />
    );
  }

  return (
    <rect
      x={cx - 10}
      y={cy - 10}
      width="20"
      height="20"
      rx="2"
      fill={colour}
      transform={`rotate(${rotation} ${cx} ${cy})`}
    />
  );
}

function extractSvg(value) {
  if (typeof value === "string") {
    const trimmed = value.trim();

    if (
      trimmed.startsWith("<svg") ||
      trimmed.startsWith("<?xml") ||
      trimmed.includes("<svg")
    ) {
      const svgStart = trimmed.indexOf("<svg");
      return trimmed.slice(svgStart);
    }

    return null;
  }

  if (!value || typeof value !== "object") {
    return null;
  }

  const candidates = [
    value.svg,
    value.svg_string,
    value.svgString,
    value.markup,
    value.html,
    value.content,
    value.image,
  ];

  for (const candidate of candidates) {
    const svg = extractSvg(candidate);
    if (svg) return svg;
  }

  return null;
}

function FigureMatrix({ matrix, questionMark = false }) {
  if (questionMark) {
    return (
      <div className="flex h-32 w-32 items-center justify-center rounded-xl border-2 border-dashed border-blue-300 bg-blue-50">
        <span className="text-4xl font-semibold text-blue-600">?</span>
      </div>
    );
  }

  const svg = extractSvg(matrix);

  if (svg) {
    return (
      <div
        className="flex h-32 w-32 items-center justify-center overflow-hidden rounded-xl border bg-white"
        dangerouslySetInnerHTML={{
          __html: svg.replace(
            "<svg",
            '<svg width="100%" height="100%" preserveAspectRatio="xMidYMid meet"'
          ),
        }}
      />
    );
  }

  const figures = Array.isArray(matrix)
    ? matrix
    : Array.isArray(matrix?.figures)
      ? matrix.figures
      : Array.isArray(matrix?.cells)
        ? matrix.cells
        : [];

  return (
    <svg
      viewBox="0 0 190 190"
      className="h-32 w-32 rounded-xl border bg-white"
    >
      <rect
        x="0"
        y="0"
        width="190"
        height="190"
        fill="none"
      />

      {figures.map((figure, index) => (
        <SvgFigure key={index} figure={figure} />
      ))}
    </svg>
  );
}

function FigureSequence({ data }) {
  const observed =
    data?.observed_matrices ??
    data?.observed ??
    data?.matrices ??
    data?.sequence ??
    [];

  const matrices = Array.isArray(observed) ? observed : [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-center gap-4">
        {matrices.map((matrix, index) => (
          <div key={index} className="text-center">
            <div className="mb-2 text-xs font-semibold text-gray-500">
              MATRIX {index + 1}
            </div>

            <FigureMatrix matrix={matrix} />
          </div>
        ))}

        <div className="text-center">
          <div className="mb-2 text-xs font-semibold text-blue-600">
            NEXT
          </div>

          <FigureMatrix questionMark />
        </div>

        <div className="text-center">
          <div className="mb-2 text-xs font-semibold text-blue-600">
            NEXT
          </div>

          <FigureMatrix questionMark />
        </div>
      </div>
    </div>
  );
}

function formatEquationRow(row, variables = []) {
  if (typeof row === "string") {
    return row;
  }

  if (!Array.isArray(row)) {
    if (row && typeof row === "object") {
      return (
        row.equation ??
        row.text ??
        row.expression ??
        row.formula ??
        JSON.stringify(row)
      );
    }

    return String(row);
  }

  if (!variables.length || row.length !== variables.length + 1) {
    return row.join("  ");
  }

  const terms = [];

  for (let i = 0; i < variables.length; i += 1) {
    const coefficient = Number(row[i]);

    if (coefficient === 0) continue;

    const variable = variables[i];

    if (terms.length === 0) {
      if (coefficient === 1) {
        terms.push(variable);
      } else if (coefficient === -1) {
        terms.push(`−${variable}`);
      } else {
        terms.push(`${coefficient}${variable}`);
      }
    } else {
      if (coefficient > 0) {
        terms.push(`+ ${coefficient === 1 ? "" : coefficient}${variable}`);
      } else {
        terms.push(`− ${Math.abs(coefficient) === 1 ? "" : Math.abs(coefficient)}${variable}`);
      }
    }
  }

  const rhs = row[row.length - 1];

  return `${terms.join(" ")} = ${rhs}`;
}

function EquationDisplay({ data }) {
  let parsed = data;

  if (typeof parsed === "string") {
    try {
      parsed = JSON.parse(parsed);
    } catch {
      parsed = {};
    }
  }

  const equations = Array.isArray(parsed?.equations)
    ? parsed.equations
    : Array.isArray(parsed?.system)
      ? parsed.system
      : Array.isArray(parsed?.equation_system)
        ? parsed.equation_system
        : [];

  const variables = Array.isArray(parsed?.variables)
    ? parsed.variables
    : [];

  if (!equations.length) {
    return (
      <div className="rounded-xl border bg-gray-50 p-6 text-center text-gray-500">
        Unable to display the equation system.
      </div>
    );
  }

  return (
    <div className="rounded-xl border bg-gray-50 p-6">
      <div className="space-y-4">
        {equations.map((equation, index) => (
          <div
            key={index}
            className="text-center font-mono text-lg font-semibold text-gray-900"
          >
            {formatEquationRow(equation, variables)}
          </div>
        ))}
      </div>
    </div>
  );
}

function normalizeLatinGrid(value) {
  let data = value;

  if (typeof data === "string") {
    try {
      data = JSON.parse(data);
    } catch {
      return [];
    }
  }

  const candidates = [
    data?.grid,
    data?.square,
    data?.matrix,
    data?.latin_square,
    data?.puzzle,
    data?.board,
    data,
  ];

  for (const candidate of candidates) {
    if (Array.isArray(candidate)) {
      return candidate;
    }

    if (candidate && typeof candidate === "object") {
      const nested =
        candidate.grid ??
        candidate.matrix ??
        candidate.square ??
        candidate.board;

      if (Array.isArray(nested)) {
        return nested;
      }
    }
  }

  return [];
}


function LatinSquare({ data }) {
  const grid = normalizeLatinGrid(data);

  if (!grid.length) {
    return (
      <div className="rounded-xl border bg-gray-50 p-6 text-center text-gray-500">
        Unable to display the Latin square.
      </div>
    );
  }

  const size = Math.max(
    grid.length,
    ...grid
      .filter(Array.isArray)
      .map((row) => row.length)
  );

  return (
    <div className="flex justify-center overflow-auto py-4">
      <div
        className="grid gap-0 overflow-hidden rounded-xl border-2 border-gray-800"
        style={{
          gridTemplateColumns: `repeat(${size}, minmax(0, 1fr))`,
        }}
      >
        {grid.map((row, r) =>
          Array.isArray(row)
            ? row.map((cell, c) => (
                <div
                  key={`${r}-${c}`}
                  className={`flex h-14 w-14 items-center justify-center border border-gray-300 bg-white text-xl font-bold ${
                    cell === "?"
                      ? "bg-blue-50 text-blue-600"
                      : "text-gray-900"
                  }`}
                >
                  {cell === null ||
                  cell === undefined ||
                  cell === ""
                    ? "?"
                    : cell}
                </div>
              ))
            : null
        )}
      </div>
    </div>
  );
}


function QuestionVisual({ question }) {
  if (!question) return null;

  // Core Mock API wraps the safe payload inside `question`.
  // Keep compatibility with both wrapped and direct question objects.
  const payload = question.question || question;
  const data = payload.question_data || {};

  if (question.category === "figure_sequence") {
    return <FigureSequence data={data} />;
  }

  if (question.category === "mathematical_equation") {
    return <EquationDisplay data={data} />;
  }

  if (question.category === "latin_square") {
    return <LatinSquare data={data} />;
  }

  return null;
}

function OptionContent({ question, option }) {
  if (!question) return null;

  if (question.category === "mathematical_equation") {
    let value = option;

    if (typeof value === "string") {
      try {
        value = JSON.parse(value);
      } catch {
        // Keep plain string.
      }
    }

    if (value && typeof value === "object" && !Array.isArray(value)) {
      return (
        <div className="space-y-1 text-center font-mono text-sm">
          {Object.entries(value).map(([key, val]) => (
            <div key={key}>
              {key} = {val}
            </div>
          ))}
        </div>
      );
    }

    return (
      <span className="text-base">
        {String(value ?? "")}
      </span>
    );
  }

  if (question.category === "figure_sequence") {
    let value = option;

    if (typeof value === "string") {
      try {
        value = JSON.parse(value);
      } catch {
        // SVG/plain string handled below.
      }
    }

    const matrix5 =
      value?.matrix_5 ??
      value?.first ??
      value?.matrix5 ??
      value?.matrix1 ??
      value?.first_matrix;

    const matrix6 =
      value?.matrix_6 ??
      value?.second ??
      value?.matrix6 ??
      value?.matrix2 ??
      value?.second_matrix;

    if (matrix5 || matrix6) {
      return (
        <div className="flex items-center justify-center gap-3">
          {matrix5 && <FigureMatrix matrix={matrix5} />}
          {matrix6 && <FigureMatrix matrix={matrix6} />}
        </div>
      );
    }

    const svg = extractSvg(value);

    if (svg) {
      return <FigureMatrix matrix={svg} />;
    }

    return (
      <span className="text-sm text-gray-500">
        Unable to display option.
      </span>
    );
  }

  if (question.category === "latin_square") {
    let value = option;

    // Production Latin options are strings such as:
    // "B|D|B"
    if (typeof value === "string") {
      const parts = value.split("|");

      return (
        <div className="flex items-center justify-center gap-2">
          {parts.map((cell, index) => (
            <div
              key={index}
              className="flex h-10 w-10 items-center justify-center rounded-md border border-gray-300 bg-white text-lg font-bold text-gray-900"
            >
              {cell}
            </div>
          ))}
        </div>
      );
    }

    const grid = normalizeLatinGrid(value);

    if (grid.length) {
      const size = Math.max(
        grid.length,
        ...grid
          .filter(Array.isArray)
          .map((row) => row.length)
      );

      return (
        <div className="flex justify-center overflow-auto">
          <div
            className="grid gap-0 overflow-hidden rounded-lg border border-gray-700"
            style={{
              gridTemplateColumns: `repeat(${size}, minmax(0, 1fr))`,
            }}
          >
            {grid.map((row, r) =>
              Array.isArray(row)
                ? row.map((cell, c) => (
                    <div
                      key={`${r}-${c}`}
                      className="flex h-9 w-9 items-center justify-center border border-gray-300 bg-white text-sm font-semibold"
                    >
                      {cell ?? "?"}
                    </div>
                  ))
                : null
            )}
          </div>
        </div>
      );
    }

    return (
      <span className="text-sm text-gray-500">
        Unable to display option.
      </span>
    );
  }

  return (
    <span className="text-base">
      {String(option ?? "")}
    </span>
  );
}

export default function CoreMockPage() {
  const router = useRouter();

  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [mock, setMock] = useState(null);
  const [current, setCurrent] = useState(0);
  const [answers, setAnswers] = useState({});
  const [remaining, setRemaining] = useState(75 * 60);
  const startAttemptedRef = useRef(false);

  useEffect(() => {
    if (startAttemptedRef.current) return;
    startAttemptedRef.current = true;
    async function startMock() {
      try {
        setLoading(true);
        setError("");

        const {
          data: { session },
        } = await supabase.auth.getSession();

        if (!session?.access_token) {
          router.push("/login");
          return;
        }

        setStarting(true);

        const data = await apiRequest("/api/mocks/core/start", {
          method: "POST",
          body: JSON.stringify({}),
        });

        if (!data.questions || data.questions.length !== 60) {
          throw new Error("Core Mock did not return 60 questions.");
        }

        setMock(data);
        setAnswers({});
        setCurrent(0);
        setRemaining(75 * 60);
      } catch (err) {
        console.error(err);
        setError(err.message || "Failed to start Core Mock.");
      } finally {
        setStarting(false);
        setLoading(false);
      }
    }

    startMock();
  }, [router]);

  useEffect(() => {
    if (!mock) return;

    const timer = setInterval(() => {
      setRemaining((value) => {
        if (value <= 1) {
          clearInterval(timer);
          return 0;
        }

        return value - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [mock]);

  const questions = useMemo(
    () =>
      (mock?.questions ?? []).map((item) => ({
        ...(item.question || item),
        question_order: item.question_order,
      })),
    [mock]
  );
  const question = questions[current];

  const section = useMemo(() => {
    if (!question) return null;

    return (
      SECTIONS.find(
        (item) => item.category === question.category
      ) || null
    );
  }, [question]);

  const sectionQuestionNumber = useMemo(() => {
    if (!question) return 0;

    const sameCategory = questions
      .slice(0, current + 1)
      .filter((q) => q.category === question.category);

    return sameCategory.length;
  }, [questions, current, question]);

  const answeredCount = Object.keys(answers).length;

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;

    return `${String(mins).padStart(2, "0")}:${String(secs).padStart(
      2,
      "0"
    )}`;
  };

  const chooseAnswer = (letter) => {
    if (!question) return;

    setAnswers((previous) => ({
      ...previous,
      [question.id]: letter,
    }));
  };

  const goToQuestion = (index) => {
    if (index >= 0 && index < questions.length) {
      setCurrent(index);
      window.scrollTo({
        top: 0,
        behavior: "smooth",
      });
    }
  };

  const finishMock = async () => {
    if (!mock?.mock_test?.id || !questions.length) {
      setError("Mock data is not available.");
      return;
    }

    const confirmed = window.confirm(
      `You have answered ${answeredCount} of ${questions.length} questions. Finish the Core Mock?`
    );

    if (!confirmed) return;

    setSubmitting(true);
    setError("");

    try {
      const submittedAnswers = Object.entries(answers).map(
        ([questionId, selectedAnswer]) => ({
          question_id: questionId,
          selected_answer: selectedAnswer,
          time_spent_seconds: 0,
        })
      );

      const totalTimeSeconds =
        Math.max(0, 75 * 60 - remaining);

      const result = await apiRequest(
        `/api/mocks/${mock.mock_test.id}/submit`,
        {
          method: "POST",
          body: JSON.stringify({
            answers: submittedAnswers,
            total_time_seconds: totalTimeSeconds,
          }),
        }
      );

      localStorage.setItem(
        "dmat_last_core_mock_result",
        JSON.stringify(result)
      );

      router.push("/mock/core/results");
    } catch (err) {
      console.error("Core mock submission failed:", err);
      setError(
        err?.message || "Failed to submit the Core Mock. Please try again."
      );
      setSubmitting(false);
    }
  };

  if (loading || starting) {
    return (
      <main className="min-h-screen bg-slate-50">
        <div className="flex min-h-screen items-center justify-center">
          <div className="rounded-2xl bg-white p-10 text-center shadow-sm">
            <div className="mb-4 text-2xl font-bold">
              Preparing Core Mock...
            </div>
            <div className="text-gray-500">
              Loading 60 verified questions
            </div>
          </div>
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="min-h-screen bg-slate-50 p-6">
        <div className="mx-auto mt-20 max-w-xl rounded-2xl border border-red-200 bg-white p-8">
          <h1 className="mb-3 text-2xl font-bold text-red-600">
            Unable to start Core Mock
          </h1>

          <p className="mb-6 text-gray-600">{error}</p>

          <div className="flex gap-3">
            <button
              onClick={() => window.location.reload()}
              className="rounded-xl bg-blue-600 px-5 py-3 font-semibold text-white"
            >
              Try Again
            </button>

            <button
              onClick={() => router.push("/practice")}
              className="rounded-xl border px-5 py-3 font-semibold"
            >
              Back to Practice
            </button>
          </div>
        </div>
      </main>
    );
  }

  if (!mock || !question) return null;

  // Core Mock API wraps the safe question payload inside `question`.
  // Normalize it here so rendering and answer options use the same shape.
  const payload = question.question || question;
  const options = payload.options || {};

  return (
    <main className="min-h-screen bg-slate-50">
      <header className="sticky top-0 z-30 border-b bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">
          <div>
            <div className="text-xl font-bold">
              <span className="text-blue-600">dMAT</span> Core Mock
            </div>

            <div className="text-sm text-gray-500">
              60 Questions · 75 Minutes
            </div>
          </div>

          <div className="flex items-center gap-5">
            <div className="text-right">
              <div className="text-xs text-gray-500">
                Time Remaining
              </div>
              <div
                className={`font-mono text-xl font-bold ${
                  remaining <= 300
                    ? "text-red-600"
                    : "text-gray-900"
                }`}
              >
                {formatTime(remaining)}
              </div>
            </div>

            <button
              onClick={finishMock}
              className="rounded-xl border border-red-300 px-5 py-2.5 font-semibold text-red-600 hover:bg-red-50"
            >
              Finish
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-5 py-6">
        <div className="mb-5 flex items-center justify-between">
          <div>
            <div className="text-sm font-semibold text-gray-500">
              {section?.title}
            </div>

            <h1 className="text-xl font-bold">
              Question {sectionQuestionNumber} of {section?.count}
            </h1>
          </div>

          <div className="text-sm text-gray-500">
            {answeredCount}/60 answered
          </div>
        </div>

        <div className="mb-6 h-2 overflow-hidden rounded-full bg-gray-200">
          <div
            className="h-full rounded-full bg-blue-600 transition-all"
            style={{
              width: `${((current + 1) / 60) * 100}%`,
            }}
          />
        </div>

        <div className="grid gap-6 lg:grid-cols-[1fr_300px]">
          <section className="rounded-2xl border bg-white p-7 shadow-sm">
            <div className="mb-5 flex flex-wrap gap-2">
              <span className="rounded-full bg-blue-50 px-3 py-1 text-sm font-semibold text-blue-700">
                {section?.title}
              </span>

              <span className="rounded-full bg-gray-100 px-3 py-1 text-sm text-gray-600">
                {question.difficulty}
              </span>
            </div>

            {question.question_text && (
              <h2 className="mb-7 text-xl font-semibold leading-relaxed">
                {question.question_text}
              </h2>
            )}

            <QuestionVisual question={question} />

            <div className="mt-8 grid gap-4 md:grid-cols-2">
              {Object.entries(options).map(([letter, value]) => {
                const selected = answers[question.id] === letter;

                return (
                  <button
                    key={letter}
                    onClick={() => chooseAnswer(letter)}
                    className={`rounded-2xl border-2 p-5 text-left transition ${
                      selected
                        ? "border-blue-600 bg-blue-50"
                        : "border-gray-200 bg-white hover:border-blue-300 hover:bg-blue-50/30"
                    }`}
                  >
                    <div className="mb-3 flex items-center gap-3">
                      <span
                        className={`flex h-9 w-9 items-center justify-center rounded-full font-bold ${
                          selected
                            ? "bg-blue-600 text-white"
                            : "bg-gray-100 text-gray-700"
                        }`}
                      >
                        {letter}
                      </span>
                    </div>

                    <OptionContent
                      question={question}
                      option={value}
                    />
                  </button>
                );
              })}
            </div>

            <div className="mt-8 flex items-center justify-between border-t pt-6">
              <button
                disabled={current === 0}
                onClick={() => goToQuestion(current - 1)}
                className="rounded-xl border px-5 py-3 font-semibold disabled:cursor-not-allowed disabled:opacity-40"
              >
                ← Previous
              </button>

              <button
                onClick={() => {
                  if (current === 59) {
                    finishMock();
                  } else {
                    goToQuestion(current + 1);
                  }
                }}
                disabled={submitting}
                className="rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {current === 59
                  ? submitting
                    ? "Submitting..."
                    : "Finish Mock"
                  : "Next →"}
              </button>
            </div>
          </section>

          <aside className="h-fit rounded-2xl border bg-white p-5 shadow-sm lg:sticky lg:top-28">
            <h3 className="mb-4 text-lg font-bold">
              Questions
            </h3>

            <div className="mb-5 flex flex-wrap gap-2">
              {questions.map((item, index) => {
                const answered = Boolean(answers[item.id]);
                const active = index === current;

                return (
                  <button
                    key={item.id}
                    onClick={() => goToQuestion(index)}
                    className={`h-10 w-10 rounded-lg border text-sm font-semibold ${
                      active
                        ? "border-blue-600 bg-blue-600 text-white"
                        : answered
                        ? "border-green-500 bg-green-50 text-green-700"
                        : "border-gray-200 bg-white text-gray-700 hover:border-blue-300"
                    }`}
                  >
                    {index + 1}
                  </button>
                );
              })}
            </div>

            <div className="space-y-3 border-t pt-5 text-sm">
              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-sm bg-blue-600" />
                Current
              </div>

              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-sm bg-green-500" />
                Answered
              </div>

              <div className="flex items-center gap-2">
                <span className="h-3 w-3 rounded-sm border" />
                Not answered
              </div>
            </div>
          </aside>
        </div>
      </div>
    </main>
  );
}
