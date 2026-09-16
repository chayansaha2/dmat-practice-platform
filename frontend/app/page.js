import Link from "next/link";

const modules = [
  {
    title: "Figure Sequences",
    description: "Practice visual patterns involving position, movement, orientation, colour and changing shapes.",
    icon: "◈",
    href: "/practice?category=figure_sequence",
  },
  {
    title: "Mathematical Equations",
    description: "Solve structured equation problems with progressively challenging levels.",
    icon: "∑",
    href: "/practice?category=mathematical_equation",
  },
  {
    title: "Latin Squares",
    description: "Train your logical pattern recognition with structured Latin Square problems.",
    icon: "▦",
    href: "/practice?category=latin_square",
  },
  {
    title: "General Academic",
    description: "Practice academic knowledge and application-based questions across subjects.",
    icon: "Aa",
    href: "/practice?category=general_academic",
  },
];

const features = [
  {
    number: "01",
    title: "Practice",
    text: "Choose a category and difficulty and work through questions at your own pace.",
  },
  {
    number: "02",
    title: "Mock Tests",
    text: "Take a timed Core Mock that combines the three cognitive practice sections.",
  },
  {
    number: "03",
    title: "Track Progress",
    text: "Review accuracy, attempts, section performance and your improvement over time.",
  },
];

export default function Home() {
  return (
    <main className="min-h-screen bg-[#f7f8fa] text-slate-900">
      {/* Navigation */}
      <header className="border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4 lg:px-8">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-900 text-lg font-bold text-white">
              d
            </div>
            <div>
              <div className="text-lg font-bold tracking-tight">dMAT Practice</div>
              <div className="text-[11px] font-medium uppercase tracking-[0.18em] text-slate-400">
                Practice Platform
              </div>
            </div>
          </Link>

          <nav className="hidden items-center gap-7 text-sm font-medium text-slate-600 md:flex">
            <Link
            href="/question-bank"
            className="text-sm font-semibold text-slate-600 hover:text-slate-900"
          >
            Question Bank
          </Link>
          <Link href="/practice" className="transition hover:text-slate-950">
              Practice
            </Link>
            <Link href="/mock/core" className="transition hover:text-slate-950">
              Core Mock
            </Link>
            <Link
            href="/donate"
            className="text-sm font-semibold text-slate-600 hover:text-slate-900"
          >
            Support ❤️
          </Link>
          <Link href="/dashboard" className="transition hover:text-slate-950">
              Dashboard
            </Link>
          </nav>

          <div className="flex items-center gap-2">
            <Link
              href="/login"
              className="hidden rounded-lg px-4 py-2 text-sm font-semibold text-slate-600 transition hover:bg-slate-100 hover:text-slate-950 sm:block"
            >
              Log in
            </Link>
            <Link
              href="/signup"
              className="rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-slate-700"
            >
              Get started
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <div className="absolute inset-x-0 top-0 -z-0 h-80 bg-gradient-to-b from-slate-100 to-transparent" />

        <div className="relative mx-auto max-w-7xl px-6 pb-20 pt-20 lg:px-8 lg:pb-28 lg:pt-28">
          <div className="max-w-4xl">
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-600 shadow-sm">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              Free dMAT practice platform
            </div>

            <h1 className="max-w-4xl text-5xl font-bold leading-[1.05] tracking-[-0.04em] text-slate-950 sm:text-6xl lg:text-7xl">
              Prepare smarter.
              <br />
              <span className="text-slate-400">Practice with purpose.</span>
            </h1>

            <p className="mt-7 max-w-2xl text-lg leading-8 text-slate-600 sm:text-xl">
              A focused practice platform for building confidence with
              figure sequences, mathematical equations, Latin squares and
              academic questions.
            </p>

            <div className="mt-9 flex flex-col gap-3 sm:flex-row">
              <Link
                href="/practice"
                className="inline-flex items-center justify-center rounded-xl bg-slate-900 px-6 py-3.5 text-sm font-bold text-white shadow-lg shadow-slate-900/10 transition hover:-translate-y-0.5 hover:bg-slate-700"
              >
                Start practicing
                <span className="ml-2">→</span>
              </Link>

              <Link
                href="/mock/core"
                className="inline-flex items-center justify-center rounded-xl border border-slate-300 bg-white px-6 py-3.5 text-sm font-bold text-slate-700 transition hover:border-slate-400 hover:bg-slate-50"
              >
                Take a Core Mock
              </Link>
            </div>
          </div>

          {/* Hero stats */}
          <div className="mt-16 grid max-w-3xl grid-cols-2 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm sm:grid-cols-4">
            {[
              ["20+", "Core questions / section"],
              ["75", "Core mock minutes"],
              ["3", "Cognitive sections"],
              ["Free", "Practice access"],
            ].map(([value, label]) => (
              <div
                key={label}
                className="border-b border-r border-slate-100 px-5 py-5 last:border-r-0 sm:border-b-0"
              >
                <div className="text-2xl font-bold tracking-tight text-slate-950">
                  {value}
                </div>
                <div className="mt-1 text-xs leading-5 text-slate-500">
                  {label}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Modules */}
      <section className="border-y border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-6 py-20 lg:px-8">
          <div className="flex flex-col justify-between gap-5 md:flex-row md:items-end">
            <div>
              <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-400">
                Practice modules
              </p>
              <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
                Train one skill at a time.
              </h2>
            </div>
            <Link
              href="/practice"
              className="text-sm font-bold text-slate-700 hover:text-slate-950"
            >
              View all practice →
            </Link>
          </div>

          <div className="mt-10 grid gap-4 md:grid-cols-2">
            {modules.map((module) => (
              <Link
                key={module.title}
                href={module.href}
                className="group rounded-2xl border border-slate-200 bg-[#fafafa] p-7 transition duration-200 hover:-translate-y-1 hover:border-slate-300 hover:bg-white hover:shadow-lg hover:shadow-slate-200/50"
              >
                <div className="flex items-start justify-between">
                  <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-slate-900 text-lg font-bold text-white">
                    {module.icon}
                  </div>
                  <span className="text-xl text-slate-300 transition group-hover:translate-x-1 group-hover:text-slate-700">
                    →
                  </span>
                </div>

                <h3 className="mt-7 text-xl font-bold text-slate-950">
                  {module.title}
                </h3>
                <p className="mt-2 max-w-lg text-sm leading-6 text-slate-500">
                  {module.description}
                </p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="bg-[#f7f8fa]">
        <div className="mx-auto max-w-7xl px-6 py-20 lg:px-8 lg:py-24">
          <div className="max-w-2xl">
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-slate-400">
              Simple workflow
            </p>
            <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-950 sm:text-4xl">
              Practice. Test. Improve.
            </h2>
            <p className="mt-4 leading-7 text-slate-600">
              Use focused practice when learning and timed mocks when you want
              to measure your performance.
            </p>
          </div>

          <div className="mt-12 grid gap-8 md:grid-cols-3">
            {features.map((feature) => (
              <div key={feature.number} className="border-t border-slate-300 pt-5">
                <div className="text-xs font-bold tracking-[0.18em] text-slate-400">
                  {feature.number}
                </div>
                <h3 className="mt-4 text-xl font-bold text-slate-950">
                  {feature.title}
                </h3>
                <p className="mt-2 text-sm leading-6 text-slate-500">
                  {feature.text}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-6 py-16 lg:px-8 lg:py-20">
        <div className="mx-auto max-w-7xl overflow-hidden rounded-3xl bg-slate-900 px-7 py-12 text-white sm:px-12 lg:flex lg:items-center lg:justify-between lg:px-14">
          <div>
            <p className="text-sm font-semibold text-slate-400">
              Ready when you are.
            </p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl">
              Start your next practice session.
            </h2>
            <p className="mt-3 max-w-xl text-sm leading-6 text-slate-400">
              No complicated setup. Pick a module and start solving.
            </p>
          </div>

          <Link
            href="/practice"
            className="mt-7 inline-flex shrink-0 items-center justify-center rounded-xl bg-white px-6 py-3.5 text-sm font-bold text-slate-950 transition hover:bg-slate-200 lg:mt-0"
          >
            Start practicing →
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-6 py-8 text-sm text-slate-500 sm:flex-row sm:items-center sm:justify-between lg:px-8">
          <div>
            <span className="font-bold text-slate-800">dMAT Practice</span>
            <span className="ml-2">© 2026</span>
          </div>

          <div className="flex gap-5">
            <Link href="/practice" className="hover:text-slate-900">
              Practice
            </Link>
            <Link href="/mock/core" className="hover:text-slate-900">
              Core Mock
            </Link>
            <Link href="/dashboard" className="hover:text-slate-900">
              Dashboard
            </Link>
          </div>
        </div>
      </footer>
    </main>
  );
}
