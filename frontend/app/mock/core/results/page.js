"use client";

import { useState } from "react";
import Link from "next/link";

const SECTION_INFO = {
  figure_sequence: "Figure Sequences",
  mathematical_equation: "Mathematical Equations",
  latin_square: "Latin Squares",
};

function formatTime(seconds) {
  const total = Math.max(0, Number(seconds) || 0);
  const minutes = Math.floor(total / 60);
  const secs = total % 60;

  return `${minutes}:${String(secs).padStart(2, "0")}`;
}

export default function CoreMockResultsPage() {
  const [result] = useState(() => {
    if (typeof window === "undefined") {
      return null;
    }

    try {
      const stored = window.localStorage.getItem(
        "dmat_last_core_mock_result"
      );

      return stored ? JSON.parse(stored) : null;
    } catch (error) {
      console.error("Failed to load mock result:", error);
      return null;
    }
  });

  if (!result) {
    return (
      <main className="min-h-screen bg-slate-50">
        <div className="mx-auto flex min-h-screen max-w-3xl items-center justify-center px-6">
          <div className="w-full rounded-2xl border bg-white p-8 text-center shadow-sm">
            <h1 className="text-2xl font-bold text-slate-900">
              Result not found
            </h1>

            <p className="mt-3 text-slate-600">
              Your Core Mock result could not be loaded.
            </p>

            <Link
              href="/mock/core"
              className="mt-6 inline-flex rounded-xl bg-blue-600 px-6 py-3 font-semibold text-white hover:bg-blue-700"
            >
              Back to Core Mock
            </Link>
          </div>
        </div>
      </main>
    );
  }

  const summary = result.result || {};
  const sections = result.sections || {};

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-8">
      <div className="mx-auto max-w-5xl">

        {/* Header */}
        <div className="mb-8 text-center">
          <p className="text-sm font-semibold uppercase tracking-wider text-blue-600">
            dMAT Practice
          </p>

          <h1 className="mt-2 text-3xl font-bold text-slate-900">
            Core Mock Result
          </h1>

          <p className="mt-2 text-slate-600">
            Your mock test has been submitted successfully.
          </p>
        </div>

        {/* Main Score */}
        <section className="rounded-2xl border bg-white p-8 text-center shadow-sm">
          <p className="text-sm font-medium text-slate-500">
            Overall Score
          </p>

          <div className="mt-2 text-5xl font-bold text-blue-600">
            {Number(summary.score || 0).toFixed(2)}%
          </div>

          <p className="mt-2 text-sm text-slate-500">
            Accuracy: {Number(summary.accuracy || 0).toFixed(2)}%
          </p>

          <div className="mt-8 grid gap-4 sm:grid-cols-4">
            <div className="rounded-xl bg-green-50 p-5">
              <p className="text-sm font-medium text-green-700">
                Correct
              </p>
              <p className="mt-1 text-2xl font-bold text-green-800">
                {summary.correct_answers || 0}
              </p>
            </div>

            <div className="rounded-xl bg-red-50 p-5">
              <p className="text-sm font-medium text-red-700">
                Incorrect
              </p>
              <p className="mt-1 text-2xl font-bold text-red-800">
                {summary.incorrect_answers || 0}
              </p>
            </div>

            <div className="rounded-xl bg-amber-50 p-5">
              <p className="text-sm font-medium text-amber-700">
                Unanswered
              </p>
              <p className="mt-1 text-2xl font-bold text-amber-800">
                {summary.unanswered_answers || 0}
              </p>
            </div>

            <div className="rounded-xl bg-slate-100 p-5">
              <p className="text-sm font-medium text-slate-600">
                Time
              </p>
              <p className="mt-1 text-2xl font-bold text-slate-800">
                {formatTime(summary.total_time_seconds)}
              </p>
            </div>
          </div>
        </section>

        {/* Section Performance */}
        <section className="mt-6 rounded-2xl border bg-white p-6 shadow-sm">
          <h2 className="text-xl font-bold text-slate-900">
            Section Performance
          </h2>

          <div className="mt-5 space-y-4">
            {Object.entries(SECTION_INFO).map(
              ([category, title]) => {
                const section = sections[category] || {};

                return (
                  <div
                    key={category}
                    className="rounded-xl border p-5"
                  >
                    <div className="flex items-center justify-between gap-4">
                      <div>
                        <h3 className="font-semibold text-slate-900">
                          {title}
                        </h3>

                        <p className="mt-1 text-sm text-slate-500">
                          {section.correct || 0} correct ·{" "}
                          {section.incorrect || 0} incorrect ·{" "}
                          {section.unanswered || 0} unanswered
                        </p>
                      </div>

                      <div className="text-right">
                        <p className="text-2xl font-bold text-blue-600">
                          {Number(section.accuracy || 0).toFixed(2)}%
                        </p>

                        <p className="text-xs text-slate-500">
                          accuracy
                        </p>
                      </div>
                    </div>

                    <div className="mt-4 h-3 overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-blue-600"
                        style={{
                          width: `${Math.min(
                            100,
                            Math.max(
                              0,
                              Number(section.accuracy || 0)
                            )
                          )}%`,
                        }}
                      />
                    </div>
                  </div>
                );
              }
            )}
          </div>
        </section>

        {/* Actions */}
        <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
          <Link
            href="/mock/core"
            className="rounded-xl bg-blue-600 px-7 py-3 text-center font-semibold text-white hover:bg-blue-700"
          >
            Try Another Core Mock
          </Link>

          <Link
            href="/dashboard"
            className="rounded-xl border bg-white px-7 py-3 text-center font-semibold text-slate-800 hover:bg-slate-50"
          >
            Go to Dashboard
          </Link>
        </div>

      </div>
    </main>
  );
}
