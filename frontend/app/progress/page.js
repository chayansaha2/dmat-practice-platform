"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { apiRequest } from "@/lib/api";

const CATEGORIES = [
  ["figure_sequence", "Figure Sequences"],
  ["mathematical_equation", "Mathematical Equations"],
  ["latin_square", "Latin Squares"],
  ["general_academic", "General Academic"],
];

function ProgressCard({ title, data }) {
  const unlock = data?.unlock || {
    unlocked: 100,
    next: 500,
    remaining: 100,
  };

  const answered = data?.answered || 0;
  const correct = data?.correct || 0;
  const accuracy = data?.accuracy || 0;

  const nextTarget = unlock.next || 5000;

  const progress =
    unlock.next === null
      ? 100
      : Math.min(
          100,
          Math.round(
            (answered /
              (unlock.next === 500
                ? 100
                : unlock.next === 1000
                ? 500
                : 1000)) *
              100
          )
        );

  return (
    <div className="rounded-2xl border bg-white p-6 shadow-sm">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">
            {title}
          </h2>

          <p className="mt-1 text-sm text-slate-500">
            {answered} answered · {correct} correct · {accuracy}% accuracy
          </p>
        </div>

        <div className="rounded-full bg-blue-50 px-3 py-1 text-sm font-bold text-blue-700">
          {unlock.unlocked.toLocaleString()} unlocked
        </div>
      </div>

      <div className="mt-6 h-3 overflow-hidden rounded-full bg-slate-100">
        <div
          className="h-full rounded-full bg-blue-600 transition-all"
          style={{ width: `${progress}%` }}
        />
      </div>

      {unlock.next ? (
        <p className="mt-4 text-sm text-slate-600">
          Answer {unlock.remaining} more questions to unlock{" "}
          <strong>{nextTarget.toLocaleString()}</strong>.
        </p>
      ) : (
        <p className="mt-4 text-sm font-semibold text-green-700">
          🎉 Full 5,000-question bank unlocked.
        </p>
      )}
    </div>
  );
}

export default function ProgressPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const result = await apiRequest("/api/progress/summary");
        setData(result);
      } catch (err) {
        setError(err.message || "Unable to load progress.");
      } finally {
        setLoading(false);
      }
    }

    load();
  }, []);

  return (
    <main className="min-h-screen bg-slate-50">
      <div className="mx-auto max-w-6xl px-5 py-12">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <Link
              href="/"
              className="text-sm font-semibold text-blue-600"
            >
              ← dMAT Practice
            </Link>

            <h1 className="mt-5 text-4xl font-bold text-slate-900">
              Your Practice Progress
            </h1>

            <p className="mt-2 text-slate-600">
              Build your question bank gradually. More questions unlock
              as you practice.
            </p>
          </div>

          <Link
            href="/question-bank"
            className="rounded-xl border px-5 py-3 text-center font-bold text-slate-700 hover:bg-slate-50"
          >
            Question Bank
          </Link>

          <Link
            href="/practice"
            className="rounded-xl bg-blue-600 px-5 py-3 text-center font-bold text-white hover:bg-blue-700"
          >
            Practice Now →
          </Link>
        </div>

        {loading && (
          <div className="mt-10 rounded-2xl border bg-white p-8 text-slate-500">
            Loading your progress...
          </div>
        )}

        {error && (
          <div className="mt-10 rounded-2xl border border-red-200 bg-red-50 p-6 text-red-700">
            {error}
          </div>
        )}

        {data && (
          <>
            <div className="mt-10 grid gap-5 sm:grid-cols-3">
              <div className="rounded-2xl border bg-white p-6">
                <p className="text-sm text-slate-500">
                  Total answered
                </p>
                <p className="mt-2 text-3xl font-bold">
                  {data.total_answered.toLocaleString()}
                </p>
              </div>

              <div className="rounded-2xl border bg-white p-6">
                <p className="text-sm text-slate-500">
                  Correct
                </p>
                <p className="mt-2 text-3xl font-bold">
                  {data.total_correct.toLocaleString()}
                </p>
              </div>

              <div className="rounded-2xl border bg-white p-6">
                <p className="text-sm text-slate-500">
                  Accuracy
                </p>
                <p className="mt-2 text-3xl font-bold">
                  {data.accuracy}%
                </p>
              </div>
            </div>

            <div className="mt-8 grid gap-5 md:grid-cols-2">
              {CATEGORIES.map(([id, title]) => (
                <ProgressCard
                  key={id}
                  title={title}
                  data={data.categories[id]}
                />
              ))}
            </div>
          </>
        )}
      </div>
    </main>
  );
}
