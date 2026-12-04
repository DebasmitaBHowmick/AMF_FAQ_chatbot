"use client";

export const EXAMPLES = [
  "What is the expense ratio of HDFC Flexi Cap Fund?",
  "What is the lock-in period for HDFC ELSS Tax Saver Fund?",
  "What is the minimum SIP for HDFC Mid Cap Fund?",
];

interface WelcomeProps {
  onPick: (question: string) => void;
  disabled: boolean;
}

export function Welcome({ onPick, disabled }: WelcomeProps) {
  return (
    <section className="py-8 sm:py-16" aria-labelledby="welcome-heading">
      <p className="mb-3 text-xs font-medium uppercase tracking-[0.18em] text-[var(--text-faint)]">
        HDFC Mutual Fund
      </p>
      <h1
        id="welcome-heading"
        className="max-w-[16ch] text-[32px] font-semibold leading-[1.12] tracking-[-0.03em] text-white sm:text-[44px] sm:leading-[1.08]"
      >
        Ask the facts.
        <br />
        Skip the noise.
      </h1>
      <p className="mt-4 max-w-[54ch] text-[15px] leading-7 text-[var(--text-muted)] sm:text-base">
        HDFC Mutual Fund · expense ratios, exit loads, SIP minimums, lock-ins and
        more — sourced from public fund pages.
      </p>

      <div className="mt-8 flex flex-col items-stretch gap-2.5 sm:mt-10 sm:flex-row sm:flex-wrap">
        {EXAMPLES.map((question) => (
          <button
            key={question}
            type="button"
            onClick={() => onPick(question)}
            disabled={disabled}
            className="group flex min-h-11 items-center justify-between gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] px-4 py-3 text-left text-[14px] leading-5 text-[var(--text-muted)] transition-colors hover:border-[#3a3a42] hover:text-white disabled:cursor-not-allowed disabled:opacity-50 sm:max-w-[calc(50%-0.625rem)]"
          >
            <span>{question}</span>
            <span
              aria-hidden="true"
              className="text-[var(--text-faint)] transition-transform group-hover:translate-x-0.5 group-hover:text-[var(--accent-end)]"
            >
              →
            </span>
          </button>
        ))}
      </div>

      <p className="mt-8 text-xs text-[var(--text-faint)]">
        Facts-only answers. One source per answer. No personal data.
      </p>
    </section>
  );
}
