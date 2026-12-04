const EXAMPLES = [
  "What is the expense ratio of HDFC Large Cap Fund?",
  "What is the exit load on HDFC ELSS Tax Saver?",
  "How do I get a capital gain statement?",
];

export default function Home() {
  return (
    <div className="flex min-h-dvh flex-col bg-black text-white">
      <header className="sticky top-0 z-10 border-b border-[var(--line)] bg-black">
        <div className="mx-auto flex h-14 w-full max-w-3xl items-center justify-between gap-4 px-4">
          <div className="flex items-center gap-2.5">
            <span
              aria-hidden="true"
              className="h-2.5 w-2.5 rounded-full bg-[linear-gradient(135deg,var(--accent-start),var(--accent-end))]"
            />
            <span className="font-semibold tracking-[-0.01em]">
              INDmoney{" "}
              <span className="font-normal text-[var(--text-muted)]">· MF Facts</span>
            </span>
          </div>
          <span className="whitespace-nowrap rounded-full border border-[var(--line)] px-2.5 py-1 text-xs text-[var(--text-muted)]">
            Facts-only
          </span>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col px-4 pb-10 pt-12 sm:pt-16">
        <section aria-label="Welcome">
          <h1 className="m-0 text-[clamp(1.9rem,5vw,2.4rem)] font-semibold leading-[1.15] tracking-[-0.03em]">
            Ask the facts. Skip the noise.
          </h1>
          <p className="mt-3.5 max-w-xl text-[0.95rem] text-[var(--text-muted)]">
            HDFC Mutual Fund · expense ratios, exit loads, SIP minimums, lock-ins and
            more — sourced from public fund pages.
          </p>

          <ul className="mt-8 flex flex-wrap gap-2.5" aria-label="Example questions">
            {EXAMPLES.map((example) => (
              <li key={example}>
                <span className="block max-w-full rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-2.5 text-left text-sm text-[var(--text-muted)]">
                  {example}
                </span>
              </li>
            ))}
          </ul>
        </section>
      </main>

      <footer className="sticky bottom-0 border-t border-[var(--line)] bg-black">
        <div className="mx-auto w-full max-w-3xl px-4 pb-[calc(1rem+env(safe-area-inset-bottom))] pt-4">
          <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-3.5">
            <textarea
              aria-label="Ask a question"
              disabled
              placeholder="Ask about expense ratio, exit load, SIP…"
              rows={1}
              className="block w-full resize-none border-0 bg-transparent text-[0.95rem] text-white outline-none placeholder:text-[var(--text-faint)] disabled:cursor-not-allowed"
            />
          </div>
          <p className="mt-2.5 text-center text-xs text-[var(--text-faint)]">
            Facts-only. No investment advice.
          </p>
        </div>
      </footer>
    </div>
  );
}
