import Link from "next/link";

const links = [
  ["Home", "/"],
  ["Question Bank", "/question-bank"],
  ["Practice", "/practice"],
  ["Core Mock", "/mock/core"],
  ["General Mock", "/mock/academic"],
  ["Dashboard", "/dashboard"],
];

export default function Navbar() {
  return (
    <header className="sticky top-0 z-50 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex min-h-[68px] max-w-7xl items-center justify-between gap-4 px-5">

        {/* BRAND */}
        <Link
          href="/"
          className="flex shrink-0 items-center gap-3"
          aria-label="Go to dMAT Practice home"
        >
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-950 text-lg font-black text-white">
            d
          </span>

          <span className="hidden sm:block">
            <span className="block text-base font-black leading-tight text-slate-900">
              dMAT Practice
            </span>

            <span className="block text-[10px] font-bold uppercase tracking-[0.18em] text-slate-400">
              Practice Platform
            </span>
          </span>
        </Link>

        {/* DESKTOP NAVIGATION */}
        <nav className="hidden items-center gap-5 lg:flex">
          {links.map(([label, href]) => (
            <Link
              key={href}
              href={href}
              className={
                label === "Home"
                  ? "rounded-lg bg-slate-950 px-3 py-2 text-sm font-bold text-white transition hover:bg-slate-800"
                  : "rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 transition hover:bg-slate-100 hover:text-slate-950"
              }
            >
              {label}
            </Link>
          ))}

          <Link
            href="/donate"
            className="rounded-lg px-3 py-2 text-sm font-bold text-slate-700 transition hover:bg-red-50 hover:text-red-600"
          >
            Support ❤️
          </Link>
        </nav>

        {/* ACCOUNT */}
        <div className="hidden items-center gap-2 sm:flex">
          <Link
            href="/login"
            className="rounded-xl px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100"
          >
            Log in
          </Link>

          <Link
            href="/signup"
            className="rounded-xl bg-slate-950 px-4 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-slate-800"
          >
            Get started
          </Link>
        </div>
      </div>

      {/* MOBILE NAVIGATION */}
      <div className="overflow-x-auto border-t border-slate-100 lg:hidden">
        <nav className="mx-auto flex min-w-max max-w-7xl items-center gap-2 px-5 py-3">

          <Link
            href="/"
            className="rounded-lg bg-slate-950 px-3 py-2 text-sm font-bold text-white"
          >
            Home
          </Link>

          <Link
            href="/question-bank"
            className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100"
          >
            Question Bank
          </Link>

          <Link
            href="/practice"
            className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100"
          >
            Practice
          </Link>

          <Link
            href="/mock/core"
            className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100"
          >
            Core Mock
          </Link>

          <Link
            href="/mock/academic"
            className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100"
          >
            General Mock
          </Link>

          <Link
            href="/dashboard"
            className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100"
          >
            Dashboard
          </Link>

          <Link
            href="/donate"
            className="rounded-lg px-3 py-2 text-sm font-bold text-red-600 hover:bg-red-50"
          >
            Support ❤️
          </Link>

        </nav>
      </div>
    </header>
  );
}
