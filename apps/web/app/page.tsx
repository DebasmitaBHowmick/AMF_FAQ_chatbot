"use client";

import { AlertCircle, Loader2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { Composer } from "../components/Composer";
import { Header } from "../components/Header";
import {
  AssistantMessage,
  PendingMessage,
  UserMessage,
} from "../components/Message";
import { PipelineDialog } from "../components/PipelineDialog";
import { Sidebar } from "../components/Sidebar";
import { Welcome } from "../components/Welcome";
import { ApiError, fetchCorpus, sendChat } from "../lib/api";
import {
  HISTORY_KEY,
  MAX_CONVERSATIONS,
  REDACTED_USER_COPY,
  appendMessage,
  deriveTitle,
  loadConversations,
  newConversationId,
  saveConversations,
} from "../lib/history";
import { PII_COPY, hasPii } from "../lib/pii";
import type {
  ChatMessage,
  ChatResponse,
  Conversation,
  CorpusInfo,
} from "../lib/types";

const MIN_PENDING_MS = 450;
const EMPTY_MESSAGES: ChatMessage[] = [];

interface AskOptions {
  conversationId?: string;
  echo?: boolean;
}

interface ChatError {
  conversationId: string;
  message: string;
}

interface LastAttempt {
  conversationId: string;
  text: string;
}

function newMessageId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return `msg_${crypto.randomUUID()}`;
  }
  return `msg_${Date.now()}_${Math.random().toString(16).slice(2)}`;
}

function toMessage(response: ChatResponse): ChatMessage {
  return {
    id: response.id,
    role: "assistant",
    answer: response.answer,
    status: response.status,
    source: response.source,
    lastUpdated: response.last_updated,
    intent: response.intent,
  };
}

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms);
  });
}

export default function Home() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [hydrated, setHydrated] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);
  const [pendingId, setPendingId] = useState<string | null>(null);
  const [error, setError] = useState<ChatError | null>(null);
  const [lastAttempt, setLastAttempt] = useState<LastAttempt | null>(null);
  const [infoOpen, setInfoOpen] = useState(false);
  const [corpus, setCorpus] = useState<CorpusInfo | null>(null);

  const scrollRef = useRef<HTMLElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const stickRef = useRef(true);

  const active = conversations.find((item) => item.id === activeId) ?? null;
  const messages = active?.messages ?? EMPTY_MESSAGES;
  const pendingHere = pending && pendingId === activeId;
  const visibleError = error && error.conversationId === activeId ? error : null;

  useEffect(() => {
    setConversations(loadConversations());
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    saveConversations(conversations);
  }, [conversations, hydrated]);

  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key !== HISTORY_KEY) return;
      const loaded = loadConversations();
      setConversations(loaded);
      setActiveId((current) =>
        current && loaded.some((item) => item.id === current) ? current : null,
      );
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  useEffect(() => {
    fetchCorpus()
      .then(setCorpus)
      .catch(() => setCorpus(null));
  }, []);

  useEffect(() => {
    if (!stickRef.current) return;
    bottomRef.current?.scrollIntoView({
      behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches
        ? "auto"
        : "smooth",
      block: "end",
    });
  }, [activeId, messages, pendingHere, visibleError]);

  useEffect(() => {
    if (!sidebarOpen) return;
    const original = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setSidebarOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = original;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [sidebarOpen]);

  const ask = async (raw: string, options: AskOptions = {}) => {
    const text = raw.trim();
    if (!text || pending) return;

    const sensitive = hasPii(text);
    const echo = options.echo !== false;
    const shownText = sensitive ? REDACTED_USER_COPY : text;
    const userMessage: ChatMessage = {
      id: newMessageId(),
      role: "user",
      answer: shownText,
      status: "answered",
      source: null,
      lastUpdated: null,
      intent: "unknown",
    };

    const resolved =
      options.conversationId &&
      conversations.some((item) => item.id === options.conversationId)
        ? options.conversationId
        : activeId && conversations.some((item) => item.id === activeId)
          ? activeId
          : null;
    const targetId = resolved ?? newConversationId();

    if (!resolved) {
      const now = Date.now();
      const conversation: Conversation = {
        id: targetId,
        title: sensitive ? "Privacy question" : deriveTitle(text),
        createdAt: now,
        updatedAt: now,
        messages: [userMessage],
      };
      setConversations((previous) =>
        [conversation, ...previous].slice(0, MAX_CONVERSATIONS),
      );
      setActiveId(targetId);
    } else if (echo) {
      setConversations((previous) =>
        appendMessage(previous, targetId, userMessage),
      );
    }

    setInput("");
    setError(null);
    setLastAttempt(null);
    setSidebarOpen(false);
    stickRef.current = true;

    // Layer 1 PII pre-check: the raw value never leaves this tab or history.
    if (sensitive) {
      setConversations((previous) =>
        appendMessage(previous, targetId, {
          id: newMessageId(),
          role: "assistant",
          answer: PII_COPY,
          status: "refused",
          source: null,
          lastUpdated: null,
          intent: "pii",
        }),
      );
      return;
    }

    setPending(true);
    setPendingId(targetId);
    try {
      const [response] = await Promise.all([
        sendChat(text),
        delay(MIN_PENDING_MS),
      ]);
      setConversations((previous) =>
        appendMessage(previous, targetId, toMessage(response)),
      );
    } catch (caught) {
      setError({
        conversationId: targetId,
        message:
          caught instanceof ApiError
            ? caught.message
            : "Something went wrong while checking the sources. Please try again.",
      });
      setLastAttempt({ conversationId: targetId, text });
    } finally {
      setPending(false);
      setPendingId(null);
    }
  };

  const newChat = () => {
    setActiveId(null);
    setInput("");
    setError(null);
    setLastAttempt(null);
    setSidebarOpen(false);
    stickRef.current = true;
    scrollRef.current?.scrollTo({ top: 0 });
  };

  const selectConversation = (id: string) => {
    setActiveId(id);
    setInput("");
    setError(null);
    setSidebarOpen(false);
    stickRef.current = true;
  };

  const deleteConversation = (id: string) => {
    setConversations((previous) =>
      previous.filter((conversation) => conversation.id !== id),
    );
    if (activeId === id) {
      setActiveId(null);
      setInput("");
    }
    setError((current) => (current?.conversationId === id ? null : current));
    setLastAttempt((current) =>
      current?.conversationId === id ? null : current,
    );
  };

  const empty = !active || messages.length === 0;

  return (
    <div className="flex h-dvh overflow-hidden bg-black text-white">
      <Sidebar
        open={sidebarOpen}
        conversations={conversations}
        activeId={activeId}
        onClose={() => setSidebarOpen(false)}
        onSelect={selectConversation}
        onNewChat={newChat}
        onDelete={deleteConversation}
        onInfo={() => setInfoOpen(true)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Header
          title={active?.title ?? null}
          hasMessages={!empty}
          onMenu={() => setSidebarOpen(true)}
          onNewChat={newChat}
          onInfo={() => setInfoOpen(true)}
        />

        <main
          ref={scrollRef}
          onScroll={() => {
            const element = scrollRef.current;
            if (!element) return;
            stickRef.current =
              element.scrollHeight - element.scrollTop - element.clientHeight <
              120;
          }}
          className="relative flex-1 overflow-y-auto overscroll-contain"
        >
          <div className="mx-auto w-full max-w-[720px] px-4 py-6 sm:px-6 sm:py-8 lg:max-w-[820px] lg:px-8">
            {empty ? (
              <Welcome onPick={ask} disabled={pending} />
            ) : (
              <div className="space-y-7" aria-live="polite" role="log">
                {messages.map((message) =>
                  message.role === "user" ? (
                    <UserMessage key={message.id} text={message.answer} />
                  ) : (
                    <AssistantMessage key={message.id} message={message} />
                  ),
                )}
                {pendingHere ? <PendingMessage /> : null}
                {visibleError ? (
                  <div
                    role="alert"
                    className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/5 px-4 py-3"
                  >
                    <AlertCircle
                      aria-hidden="true"
                      size={16}
                      className="mt-0.5 shrink-0 text-amber-300"
                    />
                    <div className="min-w-0 flex-1">
                      <p className="text-sm leading-6 text-[var(--text-muted)]">
                        {visibleError.message}
                      </p>
                      {lastAttempt?.conversationId ===
                      visibleError.conversationId ? (
                        <button
                          type="button"
                          onClick={() =>
                            ask(lastAttempt.text, {
                              conversationId: lastAttempt.conversationId,
                              echo: false,
                            })
                          }
                          disabled={pending}
                          className="mt-2 inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-[var(--line)] px-3 text-xs text-white transition-colors hover:bg-[var(--surface-2)] disabled:opacity-50"
                        >
                          {pending ? (
                            <Loader2
                              aria-hidden="true"
                              size={13}
                              className="animate-spin"
                            />
                          ) : null}
                          Try again
                        </button>
                      ) : null}
                    </div>
                  </div>
                ) : null}
              </div>
            )}
            <div ref={bottomRef} className="h-px" />
          </div>
        </main>

        <div className="relative shrink-0">
          <div
            aria-hidden="true"
            className="pointer-events-none absolute -top-10 h-10 w-full bg-gradient-to-t from-black to-transparent"
          />
          <div className="border-t border-[var(--line)] bg-black">
            <div className="mx-auto w-full max-w-[720px] px-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3 sm:px-6 lg:max-w-[820px] lg:px-8">
              <Composer
                value={input}
                onChange={setInput}
                onSend={() => ask(input)}
                disabled={false}
                pending={pending}
              />
              <div className="mt-2 flex items-center justify-between gap-3">
                <p className="text-xs text-[var(--text-faint)]">
                  Facts-only. No investment advice.
                </p>
                <button
                  type="button"
                  onClick={() => setInfoOpen(true)}
                  className="inline-flex min-h-11 items-center whitespace-nowrap text-xs text-[var(--text-faint)] transition-colors hover:text-[var(--text-muted)]"
                >
                  5-stage RAG · 6 sources
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <PipelineDialog
        open={infoOpen}
        onClose={() => setInfoOpen(false)}
        corpus={corpus}
      />
    </div>
  );
}
