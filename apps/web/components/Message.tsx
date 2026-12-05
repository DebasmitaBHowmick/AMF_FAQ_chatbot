import { Info, Shield } from "lucide-react";

import type { ChatMessage } from "../lib/types";
import { SourceCard } from "./SourceCard";

function formatDate(iso: string): string {
  const date = new Date(`${iso.slice(0, 10)}T00:00:00Z`);
  if (Number.isNaN(date.getTime())) {
    return iso;
  }
  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  }).format(date);
}

export function UserMessage({ text }: { text: string }) {
  return (
    <div className="flex justify-end">
      <div className="max-w-[85%] break-words rounded-2xl rounded-br-md bg-[var(--surface-2)] px-4 py-2.5 text-[14.5px] leading-6 text-white sm:max-w-[75%]">
        {text}
      </div>
    </div>
  );
}

export function AssistantMessage({ message }: { message: ChatMessage }) {
  const refused = message.status !== "answered";
  const Icon = refused ? Shield : null;

  return (
    <article className="flex gap-3">
      <div
        aria-hidden="true"
        className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-[var(--line)] bg-[var(--surface)]"
      >
        {Icon ? (
          <Icon size={12} className="text-[var(--text-muted)]" />
        ) : (
          <span className="h-1.5 w-1.5 rounded-full bg-[linear-gradient(135deg,var(--accent-start),var(--accent-end))]" />
        )}
      </div>

      <div className="min-w-0 flex-1">
        <p className="mb-1.5 text-[11px] font-medium uppercase tracking-[0.12em] text-[var(--text-faint)]">
          INDmoney
          {message.intent === "statement_howto" ? " · Statement help" : ""}
          {message.intent === "pii" ? " · Privacy" : ""}
        </p>
        <p className="whitespace-pre-wrap break-words text-[15px] leading-7 text-white">
          {message.answer}
        </p>
        {message.source ? <SourceCard source={message.source} /> : null}
        {message.lastUpdated ? (
          <p className="mt-2 text-xs text-[var(--text-faint)]">
            Last updated from sources: {formatDate(message.lastUpdated)}
          </p>
        ) : null}
      </div>
    </article>
  );
}

export function PendingMessage() {
  return (
    <div className="flex gap-3" role="status">
      <div
        aria-hidden="true"
        className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-[var(--line)] bg-[var(--surface)]"
      >
        <Info size={12} className="text-[var(--text-faint)]" />
      </div>
      <div>
        <p className="mb-1.5 text-[11px] font-medium uppercase tracking-[0.12em] text-[var(--text-faint)]">
          INDmoney
        </p>
        <p className="flex items-center gap-2 text-[14px] text-[var(--text-muted)]">
          <span className="flex items-center gap-1" aria-hidden="true">
            <span className="dot h-1.5 w-1.5 rounded-full bg-[var(--text-muted)]" />
            <span className="dot h-1.5 w-1.5 rounded-full bg-[var(--text-muted)]" />
            <span className="dot h-1.5 w-1.5 rounded-full bg-[var(--text-muted)]" />
          </span>
          Checking official sources…
        </p>
        <p className="mt-1 text-[11px] uppercase tracking-[0.08em] text-[var(--text-faint)]">
          Retrieval → Generation
        </p>
      </div>
    </div>
  );
}
