import Link from "next/link";

export default function DonatePage() {
  return (
    <main className="min-h-screen bg-slate-50">
      <div className="mx-auto max-w-3xl px-5 py-16">
        <Link
          href="/"
          className="text-sm font-semibold text-blue-600 hover:text-blue-700"
        >
          ← Back to dMAT Practice
        </Link>

        <section className="mt-8 rounded-3xl border bg-white p-8 shadow-sm sm:p-12">
          <div className="text-4xl">❤️</div>

          <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-900">
            Support dMAT Practice
          </h1>

          <p className="mt-5 text-lg leading-8 text-slate-600">
            dMAT Practice is built to give students a free place to
            practice, learn from mistakes, and improve over time.
          </p>

          <div className="mt-8 rounded-2xl bg-slate-50 p-6">
            <h2 className="text-xl font-bold text-slate-900">
              Want to contribute?
            </h2>

            <p className="mt-3 leading-7 text-slate-600">
              If this platform helped you and you would like to
              support its development, send an email to:
            </p>

            <a
              href="mailto:taravickers37@gmail.com?subject=dMAT%20Practice%20Support"
              className="mt-4 inline-block break-all text-lg font-bold text-blue-600 hover:text-blue-700"
            >
              taravickers37@gmail.com
            </a>

            <p className="mt-4 text-sm leading-6 text-slate-500">
              Please contact us first for the available contribution
              details. Payment information is not displayed publicly
              on this page.
            </p>
          </div>

          <div className="mt-8 border-t pt-6 text-sm leading-6 text-slate-500">
            Contributions are completely optional. The core practice
            platform remains free to use.
          </div>
        </section>
      </div>
    </main>
  );
}
