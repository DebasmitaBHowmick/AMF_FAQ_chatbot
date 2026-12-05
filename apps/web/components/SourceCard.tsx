import { ExternalLink, Globe } from "lucide-react";

import type { Source } from "../lib/types";

function domainOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "source";
  }
}

export function SourceCard({ source }: { source: Source }) {
  return (
    <a
      href={source.url}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={`${source.title} (opens in a new tab)`}
      className="group mt-3 flex w-full items-start gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] px-3.5 py-3 transition-colors hover:border-[#3a3a42] hover:bg-[var(--surface-2)] sm:max-w-md"
    >
      <Globe
        aria-hidden="true"
        size={16}
        className="mt-0.5 shrink-0 text-[var(--text-faint)]"
      />
      <span className="min-w-0 flex-1">
        <span className="block text-[11px] font-medium uppercase tracking-[0.08em] text-[var(--text-faint)]">
          Source · {domainOf(source.url)}
        </span>
        <span className="mt-0.5 block break-words text-[13px] leading-5 text-[var(--text-muted)] group-hover:text-white">
          {source.title}
        </span>
      </span>
      <ExternalLink
        aria-hidden="true"
        size={14}
        className="mt-1 shrink-0 text-[var(--text-faint)] group-hover:text-[var(--accent-end)]"
      />
    </a>
  );
}
