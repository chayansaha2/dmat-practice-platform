/* eslint-disable react-hooks/set-state-in-effect, react-hooks/exhaustive-deps */
"use client";



import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase";
import { apiRequest } from "@/lib/api";

const SECTION_ORDER = [
  "figure_sequence",
  "mathematical_equation",
  "latin_square",
];

const SECTION_NAMES = {
  figure_sequence: "Figure Sequences",
  mathematical_equation: "Mathematical Equations",
  latin_square: "Latin Squares",
  general_academic: "General Academic",
};

const DIFFICULTY_ORDER = ["easy", "medium", "hard"];

function formatTime(seconds) {
  const total = Math.max(0, Number(seconds) || 0);
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = total % 60;

  if (hours > 0) {
    return `${hours}h ${String(minutes).padStart(2, "0")}m`;
  }

  return `${minutes}:${String(secs).padStart(2, "0")}`;
}

function formatDate(value) {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "—";
  }

  return date.toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function scoreLabel(value) {
  return `${Number(value || 0).toFixed(2)}%`;
}

function ScoreBar({ value }) {
  const percentage = Math.min(
    100,
    Math.max(0, Number(value) || 0)
  );

  return (
    <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-800">
      <div
        className="h-full rounded-full bg-blue-500 transition-all duration-500"
        style={{ width: `${percentage}%` }}
      />
      <AcademicMockResults
        attempts={
          data?.mock_attempts ||
          data?.attempts ||
          data?.mock_results ||
          []
        }
      />

    </div>
  );
}

function StatCard({ label, value, detail }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <p className="text-sm text-slate-400">{label}</p>
      <p className="mt-2 text-3xl font-bold text-white">{value}</p>
      {detail && (
        <p className="mt-1 text-xs text-slate-500">
          {detail}
        </p>
      )}
    </div>
  );
}

function AccuracyChart({ history }) {
  if (!history?.length) {
    return (
      <div className="flex h-64 items-center justify-center rounded-xl border border-dashed border-slate-700">
        <p className="text-sm text-slate-500">
          Complete a mock to start your accuracy history.
        </p>
      </div>
    );
  }

  const width = 760;
  const height = 260;
  const paddingX = 45;
  const paddingY = 30;

  const points = history.map((item, index) => {
    const x =
      history.length === 1
        ? width / 2
        : paddingX +
          (index / (history.length - 1)) *
            (width - paddingX * 2);

    const score = Math.min(
      100,
      Math.max(0, Number(item.score) || 0)
    );

    const y =
      height -
      paddingY -
      (score / 100) * (height - paddingY * 2);

    return {
      x,
      y,
      score,
      date: item.date,
    };
  });

  const path = points
    .map((point, index) => {
      return `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`;
    })
    .join(" ");

  return (
    <div className="overflow-x-auto">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="h-64 min-w-[680px] w-full"
        role="img"
        aria-label="Accuracy over time"
      >
        {[0, 25, 50, 75, 100].map((value) => {
          const y =
            height -
            paddingY -
            (value / 100) *
              (height - paddingY * 2);

          return (
            <g key={value}>
              <line
                x1={paddingX}
                x2={width - paddingX}
                y1={y}
                y2={y}
                stroke="currentColor"
                className="text-slate-800"
              />
              <text
                x="8"
                y={y + 4}
                className="fill-slate-500 text-[11px]"
              >
                {value}%
              </text>
            </g>
          );
        })}

        <path
          d={path}
          fill="none"
          stroke="currentColor"
          strokeWidth="3"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="text-blue-500"
        />

        {points.map((point, index) => (
          <g key={`${point.date}-${index}`}>
            <circle
              cx={point.x}
              cy={point.y}
              r="5"
              className="fill-blue-500"
            />

            <title>
              {formatDate(point.date)}:{" "}
              {scoreLabel(point.score)}
            </title>
          </g>
        ))}
      </svg>
    </div>
  );
}



function GeneralAcademicDashboard({ attempts = [] }) {
  const latest = attempts[0];

  return (
    <section className="mt-8 rounded-2xl border border-blue-200 bg-white p-6 shadow-sm">
      <div className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-blue-600">
            Subject Mock
          </p>

          <h2 className="mt-2 text-2xl font-black text-slate-950">
            General Academic Mock
          </h2>

          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-500">
            Practice General Academic questions in a 90-minute mock and track
            your performance here.
          </p>
        </div>

        <a
          href="/mock/academic"
          className="inline-flex shrink-0 items-center justify-center rounded-xl bg-slate-950 px-5 py-3 text-sm font-bold text-white transition hover:bg-slate-800"
        >
          Start General Mock →
        </a>
      </div>

      {!latest ? (
        <div className="mt-6 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-5">
          <p className="font-bold text-slate-900">
            No General Academic Mock completed yet.
          </p>

          <p className="mt-1 text-sm text-slate-500">
            Complete your first mock and your score will appear here
            automatically.
          </p>
        </div>
      ) : (
        <>
          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            <div className="rounded-xl bg-slate-950 p-5">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Latest Score
              </p>
              <p className="mt-2 text-3xl font-black text-white">
                {Number(latest.score || 0).toFixed(1)}%
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 p-5">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Correct
              </p>
              <p className="mt-2 text-3xl font-black text-slate-950">
                {latest.correct_answers || 0}
                <span className="text-base font-semibold text-slate-400">
                  {" "} / {latest.total_questions || 0}
                </span>
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 p-5">
              <p className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Attempts
              </p>
              <p className="mt-2 text-3xl font-black text-slate-950">
                {attempts.length}
              </p>
            </div>
          </div>

          <div className="mt-6 overflow-x-auto">
            <table className="w-full min-w-[560px] text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-left text-xs uppercase tracking-wider text-slate-400">
                  <th className="px-3 py-3">Date</th>
                  <th className="px-3 py-3">Score</th>
                  <th className="px-3 py-3">Correct</th>
                  <th className="px-3 py-3">Questions</th>
                </tr>
              </thead>

              <tbody>
                {attempts.slice(0, 10).map((attempt, index) => (
                  <tr
                    key={attempt.id || index}
                    className="border-b border-slate-100 last:border-0"
                  >
                    <td className="px-3 py-3 text-slate-600">
                      {attempt.created_at
                        ? new Date(
                            attempt.created_at
                          ).toLocaleDateString()
                        : "—"}
                    </td>

                    <td className="px-3 py-3 font-bold text-slate-950">
                      {Number(attempt.score || 0).toFixed(1)}%
                    </td>

                    <td className="px-3 py-3 text-slate-600">
                      {attempt.correct_answers || 0}
                    </td>

                    <td className="px-3 py-3 text-slate-600">
                      {attempt.total_questions || 0}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </section>
  );
}

export default function DashboardPage() {
  const router = useRouter();

  const [user, setUser] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  async function loadDashboard(isRefresh = false) {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.user) {
        router.replace("/login");
        return;
      }

      setUser(session.user);

      const [data, academicData] = await Promise.all([
        apiRequest("/api/dashboard/summary"),
        apiRequest("/api/dashboard/academic-mocks"),
      ]);

      data.academic_mock_attempts =
        academicData?.academic_mock_attempts || [];

      setDashboard(data);
    } catch (err) {
      console.error("Dashboard load failed:", err);

      setError(
        err?.message ||
          "Unable to load your dashboard."
      );
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    loadDashboard();
  }, []);

  async function logout() {
    await supabase.auth.signOut();
    router.replace("/login");
  }

  const summary = dashboard?.summary;

  const totalAnswered = useMemo(() => {
    if (!summary) return 0;

    return (
      Number(summary.total_correct || 0) +
      Number(summary.total_incorrect || 0)
    );
  }, [summary]);

  if (loading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-950">
        <div className="text-center">
          <div className="mx-auto h-10 w-10 animate-spin rounded-full border-2 border-slate-700 border-t-blue-500" />
          <p className="mt-4 text-sm text-slate-400">
            Loading your dashboard...
          </p>
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-slate-950 text-white">
      <header className="border-b border-slate-800 bg-slate-950/95">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5">
          <div>
            <div className="text-2xl font-bold">
              <span className="text-blue-500">dMAT</span>{" "}
              Dashboard
            </div>

            <p className="mt-1 text-sm text-slate-400">
              Welcome back,{" "}
              <span className="text-slate-300">
                {user?.user_metadata?.name ||
                  user?.email ||
                  "Student"}
              </span>
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => loadDashboard(true)}
              disabled={refreshing}
              className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-900 disabled:opacity-50"
            >
              {refreshing ? "Refreshing..." : "Refresh"}
            </button>

            <button
              onClick={logout}
              className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-900"
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-5 py-8">
        {error && (
          <div className="mb-6 rounded-xl border border-red-900 bg-red-950/40 p-4 text-red-300">
            <p className="font-semibold">
              Unable to load dashboard
            </p>
            <p className="mt-1 text-sm">
              {error}
            </p>

            <button
              onClick={() => loadDashboard()}
              className="mt-3 rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-500"
            >
              Try Again
            </button>
          </div>
        )}

        {!dashboard && !error && (
          <div className="rounded-2xl border border-slate-800 bg-slate-900 p-8 text-center">
            <p className="text-slate-400">
              No dashboard data available yet.
            </p>
          </div>
        )}

        {dashboard && (
          <>
            {/* Quick actions */}
            <section className="mb-8 grid gap-4 sm:grid-cols-2">
              <button
                onClick={() => router.push("/mock/core")}
                className="rounded-2xl bg-blue-600 p-5 text-left transition hover:bg-blue-500"
              >
                <p className="text-lg font-bold">
                  Take Core Mock
                </p>
                <p className="mt-1 text-sm text-blue-100">
                  Practice all three cognitive sections.
                </p>
              </button>

              <button
                onClick={() => router.push("/practice")}
                className="rounded-2xl border border-slate-700 bg-slate-900 p-5 text-left transition hover:border-slate-600 hover:bg-slate-800"
              >
                <p className="text-lg font-bold">
                  Practice Questions
                </p>
                <p className="mt-1 text-sm text-slate-400">
                  Work on individual topics and difficulties.
                </p>
              </button>
            </section>

            {/* Question Bank Progress */}
            <section className="mb-8">
              <div className="mb-4">
                <p className="text-sm font-semibold uppercase tracking-wider text-blue-400">
                  Question Bank
                </p>

                <h2 className="mt-1 text-2xl font-bold text-white">
                  Your Question Bank Progress
                </h2>

                <p className="mt-1 text-sm text-slate-400">
                  Track how many unique questions you have completed
                  across the full practice bank.
                </p>
              </div>

              {dashboard.question_bank_overall && (
                <div className="mb-5 rounded-2xl border border-blue-900/50 bg-blue-950/30 p-5">
                  <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
                    <div>
                      <p className="text-sm text-blue-300">
                        Overall Question Bank
                      </p>

                      <p className="mt-1 text-3xl font-bold text-white">
                        {dashboard.question_bank_overall.completed.toLocaleString()}
                        {" "}
                        /{" "}
                        {dashboard.question_bank_overall.total_bank.toLocaleString()}
                      </p>

                      <p className="mt-1 text-sm text-slate-400">
                        unique questions completed
                        {" • "}
                        {dashboard.question_bank_overall.correct.toLocaleString()}
                        {" "}correct
                        {" • "}
                        {dashboard.question_bank_overall.accuracy.toFixed(2)}%
                        {" "}accuracy
                      </p>
                    </div>

                    <div className="w-full md:w-72">
                      <div className="flex justify-between text-xs text-slate-400">
                        <span>Bank coverage</span>
                        <span>
                          {dashboard.question_bank_overall.progress_percent.toFixed(1)}%
                        </span>
                      </div>

                      <div className="mt-2 h-3 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className="h-full rounded-full bg-blue-500 transition-all duration-500"
                          style={{
                            width: `${Math.min(
                              100,
                              Math.max(
                                0,
                                Number(
                                  dashboard.question_bank_overall
                                    .progress_percent || 0
                                )
                              )
                            )}%`,
                          }}
                        />
                      </div>
                    </div>
                  </div>
                </div>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                {[
                  "figure_sequence",
                  "mathematical_equation",
                  "latin_square",
                  "general_academic",
                ].map((category) => {
                  const item =
                    dashboard.question_bank_progress?.[category];

                  if (!item) return null;

                  return (
                    <div
                      key={category}
                      className="rounded-2xl border border-slate-800 bg-slate-900 p-5 transition hover:border-slate-700"
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div>
                          <p className="text-lg font-bold text-white">
                            {item.name}
                          </p>

                          <p className="mt-1 text-sm text-slate-500">
                            {item.completed.toLocaleString()}
                            {" / "}
                            {item.total_bank.toLocaleString()}
                            {" "}questions completed
                          </p>
                        </div>

                        <div className="rounded-lg bg-slate-800 px-3 py-1 text-xs font-semibold text-slate-300">
                          {item.unlock.toLocaleString()} unlocked
                        </div>
                      </div>

                      <div className="mt-4 h-2.5 overflow-hidden rounded-full bg-slate-800">
                        <div
                          className="h-full rounded-full bg-blue-500 transition-all duration-500"
                          style={{
                            width: `${Math.min(
                              100,
                              Math.max(
                                0,
                                Number(item.progress_percent || 0)
                              )
                            )}%`,
                          }}
                        />
                      </div>

                      <div className="mt-4 grid grid-cols-3 gap-3">
                        <div>
                          <p className="text-xs text-slate-500">
                            Correct
                          </p>
                          <p className="mt-1 font-semibold text-emerald-400">
                            {item.correct.toLocaleString()}
                          </p>
                        </div>

                        <div>
                          <p className="text-xs text-slate-500">
                            Accuracy
                          </p>
                          <p className="mt-1 font-semibold text-white">
                            {Number(item.accuracy || 0).toFixed(1)}%
                          </p>
                        </div>

                        <div>
                          <p className="text-xs text-slate-500">
                            Attempts
                          </p>
                          <p className="mt-1 font-semibold text-white">
                            {item.attempts.toLocaleString()}
                          </p>
                        </div>
                      </div>

                      <div className="mt-4 border-t border-slate-800 pt-3">
                        {item.next_unlock ? (
                          <p className="text-xs text-slate-500">
                            {item.remaining.toLocaleString()}
                            {" "}more unique questions to reach the{" "}
                            {item.next_unlock.toLocaleString()}
                            {" "}unlock.
                          </p>
                        ) : (
                          <p className="text-xs font-medium text-emerald-400">
                            Full 5,000-question practice bank unlocked.
                          </p>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </section>

            {/* Summary */}
            <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard
                label="Mock Attempts"
                value={summary.total_attempts}
                detail={`${summary.total_questions} questions attempted`}
              />

              <StatCard
                label="Average Accuracy"
                value={scoreLabel(
                  summary.average_accuracy
                )}
                detail={`${totalAnswered} questions answered`}
              />

              <StatCard
                label="Best Score"
                value={scoreLabel(summary.best_score)}
                detail="Highest mock score"
              />

              <StatCard
                label="Latest Score"
                value={scoreLabel(summary.latest_score)}
                detail="Most recent mock"
              />
            </section>

            {/* Overall question stats */}
            <section className="mt-8 rounded-2xl border border-slate-800 bg-slate-900 p-6">
              <div className="flex flex-wrap items-end justify-between gap-3">
                <div>
                  <h2 className="text-xl font-bold">
                    Overall Progress
                  </h2>
                  <p className="mt-1 text-sm text-slate-400">
                    Your cumulative Core Mock performance.
                  </p>
                </div>

                <div className="text-sm text-slate-500">
                  Total time:{" "}
                  <span className="text-slate-300">
                    {formatTime(
                      summary.total_time_seconds
                    )}
                  </span>
                </div>
              </div>

              <div className="mt-6 grid gap-4 sm:grid-cols-3">
                <div className="rounded-xl bg-emerald-950/30 p-4">
                  <p className="text-sm text-emerald-400">
                    Correct
                  </p>
                  <p className="mt-1 text-2xl font-bold text-emerald-300">
                    {summary.total_correct}
                  </p>
                </div>

                <div className="rounded-xl bg-red-950/30 p-4">
                  <p className="text-sm text-red-400">
                    Incorrect
                  </p>
                  <p className="mt-1 text-2xl font-bold text-red-300">
                    {summary.total_incorrect}
                  </p>
                </div>

                <div className="rounded-xl bg-amber-950/30 p-4">
                  <p className="text-sm text-amber-400">
                    Unanswered
                  </p>
                  <p className="mt-1 text-2xl font-bold text-amber-300">
                    {summary.total_unanswered}
                  </p>
                </div>
              </div>
            </section>

            {/* Section performance */}
            <section className="mt-8">
              <div className="mb-4">
                <h2 className="text-xl font-bold">
                  Section Performance
                </h2>
                <p className="mt-1 text-sm text-slate-400">
                  See where you are strongest and where you
                  need more practice.
                </p>
              </div>

              <div className="grid gap-4 lg:grid-cols-3">
                {SECTION_ORDER.map((key) => {
                  const section =
                    dashboard.section_stats?.[key];

                  if (!section) return null;

                  return (
                    <div
                      key={key}
                      className="rounded-2xl border border-slate-800 bg-slate-900 p-5"
                    >
                      <div className="flex items-start justify-between gap-4">
                        <div>
                          <h3 className="font-semibold">
                            {SECTION_NAMES[key]}
                          </h3>

                          <p className="mt-1 text-xs text-slate-500">
                            {section.correct} correct ·{" "}
                            {section.incorrect} incorrect ·{" "}
                            {section.unanswered} unanswered
                          </p>
                        </div>

                        <span className="text-2xl font-bold text-blue-400">
                          {scoreLabel(section.accuracy)}
                        </span>
                      </div>

                      <ScoreBar value={section.accuracy} />
                    </div>
                  );
                })}
              </div>
            </section>

            {/* Difficulty */}
            <section className="mt-8 rounded-2xl border border-slate-800 bg-slate-900 p-6">
              <div>
                <h2 className="text-xl font-bold">
                  Difficulty Performance
                </h2>
                <p className="mt-1 text-sm text-slate-400">
                  Accuracy across Easy, Medium and Hard
                  questions.
                </p>
              </div>

              <div className="mt-6 space-y-5">
                {DIFFICULTY_ORDER.map((key) => {
                  const difficulty =
                    dashboard.difficulty_stats?.[key];

                  if (!difficulty) return null;

                  return (
                    <div key={key}>
                      <div className="flex items-center justify-between">
                        <span className="font-medium capitalize text-slate-200">
                          {key}
                        </span>

                        <span className="text-sm font-semibold text-blue-400">
                          {scoreLabel(
                            difficulty.accuracy
                          )}
                        </span>
                      </div>

                      <ScoreBar
                        value={difficulty.accuracy}
                      />

                      <p className="mt-1 text-xs text-slate-500">
                        {difficulty.correct} correct out of{" "}
                        {difficulty.total}
                      </p>
                    </div>
                  );
                })}
              </div>
            </section>

            {/* Accuracy history */}
            <section className="mt-8 rounded-2xl border border-slate-800 bg-slate-900 p-6">
              <div>
                <h2 className="text-xl font-bold">
                  Accuracy Over Time
                </h2>
                <p className="mt-1 text-sm text-slate-400">
                  Track how your mock performance changes
                  over time.
                </p>
              </div>

              <div className="mt-5">
                <AccuracyChart
                  history={dashboard.accuracy_history}
                />
              </div>
            </section>


            <GeneralAcademicDashboard
              attempts={dashboard?.academic_mock_attempts || []}
            />

{/* Recent attempts */}
            <section className="mt-8 rounded-2xl border border-slate-800 bg-slate-900 p-6">
              <div className="flex items-end justify-between gap-3">
                <div>
                  <h2 className="text-xl font-bold">
                    Recent Attempts
                  </h2>
                  <p className="mt-1 text-sm text-slate-400">
                    Your latest completed Core Mocks.
                  </p>
                </div>

                <span className="text-xs text-slate-500">
                  {dashboard.recent_attempts?.length || 0}{" "}
                  shown
                </span>
              </div>

              {dashboard.recent_attempts?.length ? (
                <div className="mt-5 overflow-x-auto">
                  <table className="w-full min-w-[680px] text-left text-sm">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-500">
                        <th className="pb-3 pr-4 font-medium">
                          Date
                        </th>
                        <th className="pb-3 pr-4 font-medium">
                          Score
                        </th>
                        <th className="pb-3 pr-4 font-medium">
                          Correct
                        </th>
                        <th className="pb-3 pr-4 font-medium">
                          Incorrect
                        </th>
                        <th className="pb-3 pr-4 font-medium">
                          Unanswered
                        </th>
                        <th className="pb-3 font-medium">
                          Time
                        </th>
                      </tr>
                    </thead>

                    <tbody>
                      {dashboard.recent_attempts.map(
                        (attempt) => (
                          <tr
                            key={attempt.id}
                            className="border-b border-slate-800/70 last:border-0"
                          >
                            <td className="py-4 pr-4 text-slate-300">
                              {formatDate(
                                attempt.created_at
                              )}
                            </td>

                            <td className="py-4 pr-4 font-bold text-blue-400">
                              {scoreLabel(attempt.score)}
                            </td>

                            <td className="py-4 pr-4 text-emerald-400">
                              {attempt.correct_answers}
                            </td>

                            <td className="py-4 pr-4 text-red-400">
                              {attempt.incorrect_answers}
                            </td>

                            <td className="py-4 pr-4 text-amber-400">
                              {attempt.unanswered_answers}
                            </td>

                            <td className="py-4 text-slate-400">
                              {formatTime(
                                attempt.total_time_seconds
                              )}
                            </td>
                          </tr>
                        )
                      )}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="mt-5 rounded-xl border border-dashed border-slate-700 p-8 text-center">
                  <p className="text-slate-400">
                    No mock attempts yet.
                  </p>
                </div>
              )}
            </section>

            {/* Footer actions */}
            <section className="mt-8 flex flex-wrap justify-center gap-3 pb-8">
              <button
                onClick={() => router.push("/mock/core")}
                className="rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white transition hover:bg-blue-500"
              >
                Take Another Core Mock
              </button>

              <button
                onClick={() => router.push("/practice")}
                className="rounded-xl border border-slate-700 px-6 py-3 font-semibold text-slate-200 transition hover:bg-slate-900"
              >
                Go to Practice
              </button>
            </section>
          </>
        )}
      </div>
    </main>
  );
}
