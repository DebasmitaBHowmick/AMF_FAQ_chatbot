"use client";

import { ArrowUp } from "lucide-react";
import { useEffect, useRef } from "react";

interface ComposerProps {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  disabled: boolean;
  pending: boolean;
}

const MAX_CHARS = 500;

export function Composer({
  value,
  onChange,
  onSend,
  disabled,
  pending,
}: ComposerProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const textarea = textareaRef.current;
    if (!textarea) return;
    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(textarea.scrollHeight, 144)}px`;
  }, [value]);

  const canSend = value.trim().length > 0 && !disabled && !pending;

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        if (canSend) onSend();
      }}
      className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] transition-colors focus-within:border-[#3a3a42] focus-within:ring-2 focus-within:ring-[rgba(79,124,255,0.35)]"
    >
      <label htmlFor="composer" className="sr-only">
        Ask a question about HDFC Mutual Fund schemes
      </label>
      <div className="flex items-end gap-2 p-2 pl-4">
        <textarea
          id="composer"
          ref={textareaRef}
          value={value}
          onChange={(event) => onChange(event.target.value.slice(0, MAX_CHARS))}
          onKeyDown={(event) => {
            if (
              event.key === "Enter" &&
              !event.shiftKey &&
              !event.nativeEvent.isComposing
            ) {
              event.preventDefault();
              if (canSend) onSend();
            }
          }}
          rows={1}
          maxLength={MAX_CHARS}
          placeholder="Ask about expense ratio, exit load, SIP, lock-in…"
          className="max-h-36 min-h-10 w-full resize-none bg-transparent py-2 text-[15px] leading-6 text-white outline-none placeholder:text-[var(--text-faint)]"
        />
        <button
          type="submit"
          disabled={!canSend}
          aria-label="Send question"
          className="mb-0.5 flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-white text-black transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:bg-[var(--surface-2)] disabled:text-[var(--text-faint)]"
        >
          <ArrowUp aria-hidden="true" size={18} strokeWidth={2.4} />
        </button>
      </div>
      <div className="flex items-center justify-between px-4 pb-2">
        <span className="text-[11px] text-[var(--text-faint)]">
          Enter to send · Shift+Enter for a new line
        </span>
        {value.length >= 400 ? (
          <span
            className="text-[11px] tabular-nums text-[var(--text-faint)]"
            aria-live="polite"
          >
            {value.length}/{MAX_CHARS}
          </span>
        ) : (
          <span className="text-[11px] text-[var(--text-faint)]">
            {pending ? "Answering…" : ""}
          </span>
        )}
      </div>
    </form>
  );
}
