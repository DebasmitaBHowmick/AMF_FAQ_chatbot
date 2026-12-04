"use client";

import { Info, Plus, ShieldCheck, Trash2, X } from "lucide-react";

import { groupConversations } from "../lib/history";
import type { Conversation } from "../lib/types";

interface SidebarProps {
  open: boolean;
  conversations: Conversation[];
  activeId: string | null;
  onClose: () => void;
  onSelect: (id: string) => void;
  onNewChat: () => void;
  onDelete: (id: string) => void;
  onInfo: () => void;
}

interface SidebarContentProps extends Omit<SidebarProps, "open" | "onClose"> {
  onClose?: () => void;
}

function SidebarContent({
  conversations,
  activeId,
  onSelect,
  onNewChat,
  onDelete,
  onInfo,
  onClose,
}: SidebarContentProps) {
  const groups = groupConversations(conversations);

  return (
    <div className="flex h-full flex-col bg-[var(--surface)]">
      <div className="flex items-start justify-between gap-2 px-3 pb-2 pt-3">
        <div className="flex min-w-0 items-center gap-2.5 px-1">
          <span
            aria-hidden="true"
            className="h-2.5 w-2.5 shrink-0 rounded-full bg-[linear-gradient(135deg,var(--accent-start),var(--accent-end))]"
          />
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold leading-5 text-white">
              INDmoney{" "}
              <span aria-hidden="true" className="text-[var(--text-faint)]">
                ·
              </span>{" "}
              MF Facts
            </p>
            <p className="truncate text-[10px] uppercase tracking-[0.14em] text-[var(--text-faint)]">
              HDFC Mutual Fund
            </p>
          </div>
        </div>
        {onClose ? (
          <button
            type="button"
            onClick={onClose}
            autoFocus
            aria-label="Close conversation history"
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-[var(--text-muted)] transition-colors hover:bg-[var(--surface-2)] hover:text-white"
          >
            <X aria-hidden="true" size={18} />
          </button>
        ) : null}
      </div>

      <div className="px-2 pt-2">
        <button
          type="button"
          onClick={onNewChat}
          className="flex min-h-11 w-full items-center gap-2 rounded-xl border border-[var(--line)] bg-[var(--surface-2)]/40 px-3 text-sm font-medium text-white transition-colors hover:border-[#3a3a42] hover:bg-[var(--surface-2)]"
        >
          <Plus aria-hidden="true" size={16} />
          New chat
        </button>
      </div>

      <nav
        aria-label="Conversation history"
        className="mt-1 flex-1 overflow-y-auto px-2 pb-4"
      >
        {groups.length === 0 ? (
          <div className="px-2.5 pt-6">
            <p className="text-[13px] text-[var(--text-muted)]">
              No conversations yet.
            </p>
            <p className="mt-1 text-xs leading-5 text-[var(--text-faint)]">
              Ask a question below and it will appear here.
            </p>
          </div>
        ) : (
          groups.map((group) => (
            <div key={group.label} className="pt-4 first:pt-3">
              <p className="px-2.5 pb-1.5 text-[10px] font-medium uppercase tracking-[0.14em] text-[var(--text-faint)]">
                {group.label}
              </p>
              <ul className="space-y-0.5">
                {group.items.map((conversation) => {
                  const active = conversation.id === activeId;
                  return (
                    <li key={conversation.id} className="group relative">
                      <button
                        type="button"
                        onClick={() => onSelect(conversation.id)}
                        aria-current={active ? "page" : undefined}
                        title={conversation.title}
                        className={[
                          "flex min-h-11 w-full items-center rounded-lg py-2 pl-2.5 pr-12 text-left text-[13px] leading-5 transition-colors",
                          active
                            ? "bg-[var(--surface-2)] text-white"
                            : "text-[var(--text-muted)] hover:bg-[var(--surface-2)]/70 hover:text-white",
                        ].join(" ")}
                      >
                        <span className="truncate">{conversation.title}</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => onDelete(conversation.id)}
                        aria-label={`Delete conversation: ${conversation.title}`}
                        title="Delete conversation"
                        className="absolute right-0 top-1/2 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-md text-[var(--text-faint)] opacity-100 transition-opacity hover:bg-black/40 hover:text-white focus-visible:opacity-100 lg:opacity-0 lg:group-hover:opacity-100"
                      >
                        <Trash2 aria-hidden="true" size={14} />
                      </button>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))
        )}
      </nav>

      <div className="border-t border-[var(--line)] px-3 py-3">
        <button
          type="button"
          onClick={onInfo}
          className="flex min-h-11 items-center gap-1.5 text-xs text-[var(--text-muted)] transition-colors hover:text-white"
        >
          <Info aria-hidden="true" size={13} />
          How answers are built
        </button>
        <p className="mt-2 flex items-start gap-1.5 text-[11px] leading-4 text-[var(--text-faint)]">
          <ShieldCheck aria-hidden="true" size={13} className="mt-px shrink-0" />
          History stays in this browser.
        </p>
        <p className="mt-1 text-[10px] leading-4 text-[var(--text-faint)]">
          Facts-only. No investment advice.
        </p>
      </div>
    </div>
  );
}

export function Sidebar({
  open,
  conversations,
  activeId,
  onClose,
  onSelect,
  onNewChat,
  onDelete,
  onInfo,
}: SidebarProps) {
  const shared = {
    conversations,
    activeId,
    onSelect,
    onNewChat,
    onDelete,
    onInfo,
  };

  return (
    <>
      <aside className="hidden w-[272px] shrink-0 border-r border-[var(--line)] lg:block">
        <SidebarContent {...shared} />
      </aside>

      {open ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            type="button"
            onClick={onClose}
            aria-label="Close conversation history"
            className="absolute inset-0 bg-black/70"
          />
          <aside
            role="dialog"
            aria-modal="true"
            aria-label="Conversation history"
            className="drawer-in absolute inset-y-0 left-0 w-[86vw] max-w-[320px] border-r border-[var(--line)] shadow-2xl"
          >
            <SidebarContent {...shared} onClose={onClose} />
          </aside>
        </div>
      ) : null}
    </>
  );
}
