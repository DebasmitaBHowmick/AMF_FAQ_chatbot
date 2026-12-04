import { Info, PanelLeft, RotateCcw } from "lucide-react";

interface HeaderProps {
  title: string | null;
  hasMessages: boolean;
  onMenu: () => void;
  onNewChat: () => void;
  onInfo: () => void;
}

export function Header({
  title,
  hasMessages,
  onMenu,
  onNewChat,
  onInfo,
}: HeaderProps) {
  return (
    <header className="sticky top-0 z-20 shrink-0 border-b border-[var(--line)] bg-black/90 backdrop-blur">
      <div className="mx-auto flex h-14 w-full max-w-[720px] items-center justify-between gap-3 px-4 sm:px-6 lg:max-w-[820px] lg:px-8">
        <div className="flex min-w-0 items-center gap-2.5">
          <button
            type="button"
            onClick={onMenu}
            aria-label="Open conversation history"
            className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full text-[var(--text-muted)] transition-colors hover:bg-[var(--surface-2)] hover:text-white lg:hidden"
          >
            <PanelLeft aria-hidden="true" size={18} />
          </button>

          <span
            aria-hidden="true"
            className="h-2.5 w-2.5 shrink-0 rounded-full bg-[linear-gradient(135deg,var(--accent-start),var(--accent-end))] lg:hidden"
          />
          <span className="truncate text-[15px] tracking-[-0.01em] lg:hidden">
            <span className="hidden font-semibold sm:inline">INDmoney</span>
            <span
              aria-hidden="true"
              className="hidden text-[var(--text-faint)] sm:inline"
            >
              {" · "}
            </span>
            <span className="font-semibold">MF Facts</span>
          </span>

          <span className="hidden min-w-0 truncate text-sm text-[var(--text-muted)] lg:block">
            {title || "HDFC Mutual Fund"}
          </span>
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          <span className="hidden whitespace-nowrap rounded-full border border-[var(--line)] px-2.5 py-1 text-xs text-[var(--text-muted)] sm:inline">
            Facts-only
          </span>
          <button
            type="button"
            onClick={onInfo}
            aria-label="About the RAG pipeline"
            className="flex h-11 w-11 items-center justify-center rounded-full text-[var(--text-muted)] transition-colors hover:bg-[var(--surface-2)] hover:text-white"
          >
            <Info aria-hidden="true" size={17} />
          </button>
          {hasMessages ? (
            <button
              type="button"
              onClick={onNewChat}
              className="flex h-11 min-w-11 items-center justify-center gap-1.5 rounded-full px-2.5 text-xs text-[var(--text-muted)] transition-colors hover:bg-[var(--surface-2)] hover:text-white lg:hidden"
            >
              <RotateCcw aria-hidden="true" size={14} />
              <span className="hidden sm:inline">New chat</span>
              <span className="sr-only sm:hidden">New chat</span>
            </button>
          ) : null}
        </div>
      </div>
    </header>
  );
}
