"use client";

import {
  Cpu,
  Database,
  FileText,
  Layers,
  Search,
  Sparkles,
  X,
} from "lucide-react";
import { useEffect, useRef } from "react";

import type { CorpusInfo } from "../lib/types";

interface PipelineDialogProps {
  open: boolean;
  onClose: () => void;
  corpus: CorpusInfo | null;
}

const STAGES = [
  {
    number: 1,
    label: "Loading",
    when: "Build time",
    detail: "Six allowlisted pages fetched and snapshotted with SHA-256.",
    Icon: FileText,
  },
  {
    number: 2,
    label: "Chunking",
    when: "Build time",
    detail: "Facts, bounded prose and ordered steps with citation metadata.",
    Icon: Layers,
  },
  {
    number: 3,
    label: "Embedding",
    when: "Build time",
    detail: "all-MiniLM-L6-v2, 384 dimensions, persisted in Chroma with cosine.",
    Icon: Cpu,
  },
  {
    number: 4,
    label: "Retrieval",
    when: "Per question",
    detail: "Scheme filter, attribute match, hybrid rerank, top five chunks.",
    Icon: Search,
  },
  {
    number: 5,
    label: "Generation",
    when: "Per question",
    detail: "Grounded Gemini answer, one citation, validator, safe fallback.",
    Icon: Sparkles,
  },
] as const;

export function PipelineDialog({ open, onClose, corpus }: PipelineDialogProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
      closeRef.current?.focus();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open]);

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="pipeline-title"
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      onClose={onClose}
      onClick={(event) => {
        if (event.target === dialogRef.current) onClose();
      }}
      className="m-auto w-[calc(100%-2rem)] max-w-lg rounded-2xl border border-[var(--line)] bg-[var(--surface)] p-0 text-white backdrop:bg-black/70"
    >
      <div className="flex items-start justify-between gap-4 border-b border-[var(--line)] px-5 py-4">
        <div>
          <h2 id="pipeline-title" className="text-base font-semibold">
            RAG pipeline
          </h2>
          <p className="mt-1 text-xs text-[var(--text-muted)]">
            Five explicit stages. Offline index, then online answer.
          </p>
        </div>
        <button
          ref={closeRef}
          type="button"
          onClick={onClose}
          aria-label="Close pipeline details"
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-[var(--text-muted)] transition-colors hover:bg-[var(--surface-2)] hover:text-white"
        >
          <X aria-hidden="true" size={17} />
        </button>
      </div>

      <div className="max-h-[70dvh] overflow-y-auto px-5 py-4">
        <ol className="space-y-3">
          {STAGES.map(({ number, label, when, detail, Icon }) => (
            <li key={label} className="flex gap-3">
              <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[var(--line)] bg-black">
                <Icon
                  aria-hidden="true"
                  size={14}
                  className="text-[var(--accent-end)]"
                />
              </span>
              <span className="min-w-0">
                <span className="flex flex-wrap items-baseline gap-x-2">
                  <span className="text-sm font-medium text-white">
                    {number}. {label}
                  </span>
                  <span className="text-[10px] uppercase tracking-[0.1em] text-[var(--text-faint)]">
                    {when}
                  </span>
                </span>
                <span className="mt-0.5 block text-xs leading-5 text-[var(--text-muted)]">
                  {detail}
                </span>
              </span>
            </li>
          ))}
        </ol>

        <div className="mt-5 flex flex-wrap gap-2 border-t border-[var(--line)] pt-4 text-[11px] text-[var(--text-muted)]">
          <span className="flex items-center gap-1.5 rounded-full border border-[var(--line)] px-2.5 py-1">
            <Database aria-hidden="true" size={12} />
            {corpus ? `${corpus.documents.length} sources` : "6 sources"}
          </span>
          <span className="rounded-full border border-[var(--line)] px-2.5 py-1">
            {corpus ? `${corpus.chunk_count} chunks` : "Indexed chunks"}
          </span>
          {corpus?.corpus_date ? (
            <span className="rounded-full border border-[var(--line)] px-2.5 py-1">
              Corpus {corpus.corpus_date}
            </span>
          ) : null}
        </div>

        <p className="mt-4 text-xs leading-5 text-[var(--text-faint)]">
          One citation per answer. Facts only. No personal data is stored, and the
          browser never sees the model key.
        </p>
      </div>
    </dialog>
  );
}
