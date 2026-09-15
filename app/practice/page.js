"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { supabase } from "@/lib/supabase";
import { apiRequest } from "@/lib/api";

const categories = [
  {
    id: "figure_sequence",
    title: "Figure Sequences",
    description:
      "Find the figure that logically comes next in the sequence.",
    icon: "◈",
  },
  {
    id: "mathematical_equation",
    title: "Mathematical Equations",
    description:
      "Solve systems of equations and identify the correct solution.",
    icon: "∑",
  },
  {
    id: "latin_square",
    title: "Latin Squares",
    description:
      "Complete the missing element while following row and column rules.",
    icon: "▦",
  },
  {
    id: "general_academic",
    title: "General Academic",
    description:
      "Practice questions across academic and knowledge-based subjects.",
    icon: "✦",
  },
];

const difficulties = [
  {
    id: "",
    title: "Mixed",
    description: "A balanced combination",
  },
  {
    id: "easy",
    title: "Easy",
    description: "Build your fundamentals",
  },
  {
    id: "medium",
    title: "Medium",
    description: "Challenge yourself",
  },
  {
    id: "hard",
    title: "Hard",
    description: "Push your limits",
  },
];

export default function PracticePage() {
  const router = useRouter();

  const [category, setCategory] = useState("figure_sequence");
  const [difficulty, setDifficulty] = useState("");
  const [questionCount, setQuestionCount] = useState(10);

  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    async function checkAuth() {
      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session?.user) {
        router.replace("/login");
        return;
      }

      setUser(session.user);
      setLoading(false);
    }

    checkAuth();
  }, [router]);

  async function startPractice() {
    setStarting(true);
    setError("");

    try {
      const data = await apiRequest("/api/practice/start", {
        method: "POST",
        body: JSON.stringify({
          category,
          difficulty: difficulty || null,
          question_count: questionCount,
        }),
      });

      router.push(`/practice/${data.session_id}`);
    } catch (err) {
      setError(err.message || "Could not start practice.");
    } finally {
      setStarting(false);
    }
  }

  if (loading) {
    return (
      <main className="min-h-screen bg-[#f7f8fc] flex items-center justify-center">
        <p className="text-slate-500">Loading...</p>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#f7f8fc] text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
          <button
            onClick={() => router.push("/dashboard")}
            className="text-xl font-bold tracking-tight"
          >
            dMAT<span className="text-blue-600">.</span>
          </button>

          <div className="flex items-center gap-4">
            <span className="hidden text-sm text-slate-500 sm:block">
              {user?.email}
            </span>

            <button
              onClick={() => router.push("/dashboard")}
              className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium hover:bg-slate-50"
            >
              Dashboard
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-6xl px-6 py-12">
        <section className="mb-10">
          <p className="mb-3 text-sm font-semibold uppercase tracking-wider text-blue-600">
            Practice Center
          </p>

          <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
            Practice smarter.
          </h1>

          <p className="mt-4 max-w-2xl text-lg leading-8 text-slate-500">
            Choose a module, set your difficulty, and start practicing with
            questions from the verified dMAT question bank.
          </p>
        </section>

        <section className="mb-10">
          <div className="mb-4">
            <h2 className="text-xl font-bold">1. Choose a module</h2>
            <p className="mt-1 text-sm text-slate-500">
              Select the area you want to practice.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {categories.map((item) => {
              const selected = category === item.id;

              return (
                <button
                  key={item.id}
                  onClick={() => setCategory(item.id)}
                  className={`rounded-2xl border p-6 text-left transition ${
                    selected
                      ? "border-blue-500 bg-blue-50 ring-2 ring-blue-100"
                      : "border-slate-200 bg-white hover:border-slate-300 hover:shadow-sm"
                  }`}
                >
                  <div className="flex items-start gap-5">
                    <div
                      className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl text-xl font-bold ${
                        selected
                          ? "bg-blue-600 text-white"
                          : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {item.icon}
                    </div>

                    <div>
                      <h3 className="font-bold">{item.title}</h3>

                      <p className="mt-2 text-sm leading-6 text-slate-500">
                        {item.description}
                      </p>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        <section className="mb-10">
          <div className="mb-4">
            <h2 className="text-xl font-bold">2. Choose difficulty</h2>
            <p className="mt-1 text-sm text-slate-500">
              Mixed mode uses questions across all available difficulty levels.
            </p>
          </div>

          <div className="grid gap-3 sm:grid-cols-4">
            {difficulties.map((item) => {
              const selected = difficulty === item.id;

              return (
                <button
                  key={item.id || "mixed"}
                  onClick={() => setDifficulty(item.id)}
                  className={`rounded-xl border p-4 text-left transition ${
                    selected
                      ? "border-blue-500 bg-blue-50"
                      : "border-slate-200 bg-white hover:border-slate-300"
                  }`}
                >
                  <div className="font-semibold">{item.title}</div>

                  <div className="mt-1 text-xs text-slate-500">
                    {item.description}
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        <section className="mb-10">
          <div className="mb-4">
            <h2 className="text-xl font-bold">3. Number of questions</h2>
          </div>

          <div className="flex flex-wrap gap-3">
            {[5, 10, 20, 30, 50].map((count) => (
              <button
                key={count}
                onClick={() => setQuestionCount(count)}
                className={`rounded-xl border px-6 py-3 font-semibold transition ${
                  questionCount === count
                    ? "border-blue-500 bg-blue-600 text-white"
                    : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                {count}
              </button>
            ))}
          </div>
        </section>

        {error && (
          <div className="mb-6 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        <section className="rounded-2xl bg-slate-900 p-6 text-white sm:p-8">
          <div className="flex flex-col justify-between gap-6 sm:flex-row sm:items-center">
            <div>
              <p className="text-sm text-slate-400">Ready?</p>

              <h2 className="mt-1 text-2xl font-bold">
                Start your practice session
              </h2>

              <p className="mt-2 text-sm text-slate-400">
                {questionCount} questions ·{" "}
                {categories.find((item) => item.id === category)?.title} ·{" "}
                {difficulty
                  ? difficulty.charAt(0).toUpperCase() + difficulty.slice(1)
                  : "Mixed"}
              </p>
            </div>

            <button
              onClick={startPractice}
              disabled={starting}
              className="rounded-xl bg-blue-600 px-7 py-4 font-bold transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {starting ? "Starting..." : "Start Practice →"}
            </button>
          </div>
        </section>
      </div>
    </main>
  );
}
