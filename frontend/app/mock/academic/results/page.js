"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

function formatTime(seconds) {
  const total = Math.max(0, Number(seconds) || 0);
  const mins = Math.floor(total / 60);
  const secs = total % 60;

  return `${mins}:${String(secs).padStart(2, "0")}`;
}

export default function GeneralAcademicResultsPage() {
  const [result, setResult] = useState(null);

  useEffect(() => {
    const timer = setTimeout(() => {
      try {
        const stored = localStorage.getItem(
          "dmat_last_academic_mock_result"
        );

        if (stored) {
          setResult(JSON.parse(stored));
        }
      } catch (error) {
        console.error(
          "Failed to load academic result:",
          error
        );
      }
    }, 0);

    return () => clearTimeout(timer);
  }, []);

  if (!result) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50 px-6">
        <div className="rounded-2xl border bg-white p-8 text-center shadow-sm">
          <h1 className="text-2xl font-bold text-slate-900">
            Result not found
          </h1>

          <p className="mt-3 text-slate-500">
            Your General Academic result could not be loaded.
          </p>

          <Link
            href="/mock/academic"
            className="mt-6 inline-flex rounded-xl bg-slate-900 px-6 py-3 font-semibold text-white"
          >
            Start Again
          </Link>
        </div>
      </main>
    );
  }

  const summary = result.result || {};
  const difficulty = result.difficulty_stats || {};

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-10 sm:px-6">
      <div className="mx-auto max-w-5xl">
        <div className="text-center">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-blue-600">
            dMAT Practice
          </p>

          <h1 className="mt-3 text-3xl font-bold text-slate-950 sm:text-4xl">
            General Academic Result
          </h1>

          <p className="mt-2 text-slate-500">
            Your 90-minute practice mock has been submitted.
          </p>
        </div>

        <section className="mt-8 rounded-2xl border bg-white p-8 text-center shadow-sm">
          <p className="text-sm font-medium text-slate-500">
            Overall Accuracy
          </p>

          <div className="mt-2 text-6xl font-bold text-blue-600">
            {Number(summary.accuracy || 0).toFixed(2)}%
          </div>

          <div className="mt-8 grid gap-4 sm:grid-cols-4">
            <div className="rounded-xl bg-green-50 p-5">
              <p className="text-sm font-medium text-green-700">
                Correct
              </p>
              <p className="mt-1 text-3xl font-bold text-green-800">
                {summary.correct_answers || 0}
              </p>
            </div>

            <div className="rounded-xl bg-red-50 p-5">
              <p className="text-sm font-medium text-red-700">
                Incorrect
              </p>
              <p className="mt-1 text-3xl font-bold text-red-800">
                {summary.incorrect_answers || 0}
              </p>
            </div>

            <div className="rounded-xl bg-amber-50 p-5">
              <p className="text-sm font-medium text-amber-700">
                Unanswered
              </p>
              <p className="mt-1 text-3xl font-bold text-amber-800">
                {summary.unanswered_answers || 0}
              </p>
            </div>

            <div className="rounded-xl bg-slate-100 p-5">
              <p className="text-sm font-medium text-slate-600">
                Time
              </p>
              <p className="mt-1 text-3xl font-bold text-slate-800">
                {formatTime(
                  summary.total_time_seconds
                )}
              </p>
            </div>
          </div>
        </section>

        <section className="mt-6 rounded-2xl border bg-white p-6 shadow-sm">
          <h2 className="text-xl font-bold text-slate-900">
            Difficulty Performance
          </h2>

          <div className="mt-5 grid gap-4 md:grid-cols-3">
            {[
              ["easy", "Easy"],
              ["medium", "Medium"],
              ["hard", "Hard"],
            ].map(([key, title]) => {
              const item =
                difficulty[key] || {};

              return (
                <div
                  key={key}
                  className="rounded-xl border p-5"
                >
                  <div className="flex items-center justify-between">
                    <h3 className="font-bold text-slate-900">
                      {title}
                    </h3>

                    <span className="text-xl font-bold text-blue-600">
                      {Number(
                        item.accuracy || 0
                      ).toFixed(2)}
                      %
                    </span>
                  </div>

                  <p className="mt-3 text-sm text-slate-500">
                    {item.correct || 0} correct ·{" "}
                    {item.incorrect || 0} incorrect ·{" "}
                    {item.unanswered || 0} unanswered
                  </p>
                </div>
              );
            })}
          </div>
        </section>

        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Link
            href="/mock/academic"
            className="rounded-xl bg-slate-900 px-6 py-3 font-semibold text-white"
          >
            Take Another Mock
          </Link>

          <Link
            href="/dashboard"
            className="rounded-xl border border-slate-300 bg-white px-6 py-3 font-semibold text-slate-700"
          >
            Dashboard
          </Link>

          <Link
            href="/practice?category=general_academic"
            className="rounded-xl border border-slate-300 bg-white px-6 py-3 font-semibold text-slate-700"
          >
            Practice Questions
          </Link>
        </div>
      </div>
    </main>
  );
}
