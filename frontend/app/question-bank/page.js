"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiRequest } from "@/lib/api";

const modules = [
  {
    id: "figure_sequence",
    title: "Figure Sequences",
    description:
      "Practice visual sequence reasoning with progressively varied patterns.",
    icon: "◈",
  },
  {
    id: "mathematical_equation",
    title: "Mathematical Equations",
    description:
      "Train systematic mathematical reasoning with generated equation problems.",
    icon: "∑",
  },
  {
    id: "latin_square",
    title: "Latin Squares",
    description:
      "Build logical pattern recognition through Latin-square problems.",
    icon: "▦",
  },
  {
    id: "general_academic",
    title: "General Academic",
    description:
      "Practice knowledge and application questions across academic subjects.",
    icon: "◆",
  },
];

const unlocks = [
  {
    amount: 100,
    label: "Starter",
    condition: "Available from the beginning",
  },
  {
    amount: 500,
    label: "Level 2",
    condition: "Unlock after 100 completed questions",
  },
  {
    amount: 1000,
    label: "Level 3",
    condition: "Unlock after 500 completed questions",
  },
  {
    amount: 5000,
    label: "Full Bank",
    condition: "Unlock after 1,000 completed questions",
  },
];

export default function QuestionBankPage() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const result = await apiRequest("/api/bank/stats");
        setStats(result);
      } catch (err) {
        setError(err.message || "Unable to load question bank.");
      }
    }

    load();
  }, []);

  const total = stats?.total || 20000;

  return (
    <main className="min-h-screen bg-slate-50">
      <div className="mx-auto max-w-7xl px-5 py-12">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <Link
              href="/"
              className="text-sm font-semibold text-blue-600 hover:text-blue-700"
            >
              ← dMAT Practice
            </Link>

            <h1 className="mt-5 text-4xl font-black tracking-tight text-slate-900">
              Question Bank
            </h1>

            <p className="mt-3 max-w-2xl text-lg leading-8 text-slate-600">
              Start with a manageable set of questions and unlock more as
              you complete your practice.
            </p>
          </div>

          <Link
            href="/practice"
            className="rounded-xl bg-blue-600 px-5 py-3 text-center font-bold text-white shadow-sm hover:bg-blue-700"
          >
            Start Practicing →
          </Link>
        </div>

        <section className="mt-10 rounded-3xl border bg-white p-7 shadow-sm">
          <div className="grid gap-6 sm:grid-cols-3">
            <div>
              <p className="text-sm font-semibold text-slate-500">
                Total verified bank
              </p>
              <p className="mt-2 text-4xl font-black text-slate-900">
                {total.toLocaleString()}+
              </p>
            </div>

            <div>
              <p className="text-sm font-semibold text-slate-500">
                Practice modules
              </p>
              <p className="mt-2 text-4xl font-black text-slate-900">
                4
              </p>
            </div>

            <div>
              <p className="text-sm font-semibold text-slate-500">
                Maximum module bank
              </p>
              <p className="mt-2 text-4xl font-black text-slate-900">
                5,000
              </p>
            </div>
          </div>
        </section>

        {error && (
          <div className="mt-6 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
            Live bank statistics are temporarily unavailable.
          </div>
        )}

        <section className="mt-8 grid gap-5 md:grid-cols-2">
          {modules.map((module) => {
            const item = stats?.categories?.[module.id];

            return (
              <article
                key={module.id}
                className="rounded-3xl border bg-white p-7 shadow-sm"
              >
                <div className="flex items-start justify-between gap-5">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-2xl font-black text-blue-700">
                    {module.icon}
                  </div>

                  <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-600">
                    {item?.total?.toLocaleString() || "5,000"} questions
                  </span>
                </div>

                <h2 className="mt-6 text-2xl font-black text-slate-900">
                  {module.title}
                </h2>

                <p className="mt-2 leading-7 text-slate-600">
                  {module.description}
                </p>

                {item && (
                  <div className="mt-6 grid grid-cols-3 gap-2 text-center">
                    <div className="rounded-xl bg-slate-50 p-3">
                      <p className="text-xs text-slate-500">Easy</p>
                      <p className="mt-1 font-bold">
                        {item.easy.toLocaleString()}
                      </p>
                    </div>

                    <div className="rounded-xl bg-slate-50 p-3">
                      <p className="text-xs text-slate-500">Medium</p>
                      <p className="mt-1 font-bold">
                        {item.medium.toLocaleString()}
                      </p>
                    </div>

                    <div className="rounded-xl bg-slate-50 p-3">
                      <p className="text-xs text-slate-500">Hard</p>
                      <p className="mt-1 font-bold">
                        {item.hard.toLocaleString()}
                      </p>
                    </div>
                  </div>
                )}
              </article>
            );
          })}
        </section>

        <section className="mt-10 rounded-3xl border bg-white p-7 shadow-sm">
          <h2 className="text-2xl font-black text-slate-900">
            Gradual unlock system
          </h2>

          <p className="mt-2 text-slate-600">
            You do not need to think about thousands of questions at once.
            Build your progress step by step.
          </p>

          <div className="mt-7 grid gap-4 md:grid-cols-4">
            {unlocks.map((level, index) => (
              <div
                key={level.amount}
                className={`rounded-2xl border p-5 ${
                  index === 0
                    ? "border-blue-200 bg-blue-50"
                    : "bg-slate-50"
                }`}
              >
                <p className="text-sm font-bold text-slate-500">
                  {level.label}
                </p>

                <p className="mt-2 text-3xl font-black text-slate-900">
                  {level.amount.toLocaleString()}
                </p>

                <p className="mt-3 text-sm leading-6 text-slate-600">
                  {level.condition}
                </p>
              </div>
            ))}
          </div>

          <div className="mt-7 flex flex-wrap gap-3">
            <Link
              href="/progress"
              className="rounded-xl bg-slate-900 px-5 py-3 font-bold text-white hover:bg-slate-800"
            >
              View My Progress
            </Link>

            <Link
              href="/practice"
              className="rounded-xl border px-5 py-3 font-bold text-slate-700 hover:bg-slate-50"
            >
              Practice Now
            </Link>
          </div>
        </section>
      </div>
    </main>
  );
}
