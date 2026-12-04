import type { ChatMessage, Conversation } from "./types";

export const HISTORY_KEY = "indmoney.mf.facts.history.v1";
export const MAX_CONVERSATIONS = 50;
export const MAX_MESSAGES_PER_CONVERSATION = 200;

export const REDACTED_USER_COPY =
  "Personal data hidden — not sent or stored by this browser.";

export type ConversationGroup = {
  label: string;
  items: Conversation[];
};

export function newConversationId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return `conv_${crypto.randomUUID()}`;
  }
  return `conv_${Date.now()}_${Math.random().toString(16).slice(2)}`;
}

export function deriveTitle(question: string): string {
  const clean = question.replace(/\s+/g, " ").trim();
  if (!clean) return "New conversation";
  if (clean.length <= 44) return clean;
  return `${clean.slice(0, 44).trimEnd()}…`;
}

function isMessage(value: unknown): value is ChatMessage {
  if (!value || typeof value !== "object") return false;
  const message = value as Partial<ChatMessage>;
  return (
    typeof message.id === "string" &&
    (message.role === "user" || message.role === "assistant") &&
    typeof message.answer === "string" &&
    (message.status === "answered" ||
      message.status === "refused" ||
      message.status === "no_answer") &&
    (message.source === null ||
      (typeof message.source === "object" &&
        typeof message.source?.title === "string" &&
        typeof message.source?.url === "string")) &&
    (message.lastUpdated === null || typeof message.lastUpdated === "string") &&
    typeof message.intent === "string"
  );
}

function isConversation(value: unknown): value is Conversation {
  if (!value || typeof value !== "object") return false;
  const conversation = value as Partial<Conversation>;
  return (
    typeof conversation.id === "string" &&
    typeof conversation.title === "string" &&
    typeof conversation.createdAt === "number" &&
    typeof conversation.updatedAt === "number" &&
    Array.isArray(conversation.messages) &&
    conversation.messages.every(isMessage)
  );
}

export function loadConversations(): Conversation[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(HISTORY_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed
      .filter(isConversation)
      .slice(0, MAX_CONVERSATIONS)
      .sort((a, b) => b.updatedAt - a.updatedAt);
  } catch {
    return [];
  }
}

export function saveConversations(conversations: Conversation[]): void {
  if (typeof window === "undefined") return;
  const trimmed = conversations.slice(0, MAX_CONVERSATIONS).map((conversation) => ({
    ...conversation,
    messages: conversation.messages.slice(-MAX_MESSAGES_PER_CONVERSATION),
  }));
  try {
    window.localStorage.setItem(HISTORY_KEY, JSON.stringify(trimmed));
  } catch {
    // Quota or private-mode failure: keep the current session working.
    try {
      window.localStorage.setItem(
        HISTORY_KEY,
        JSON.stringify(trimmed.slice(0, 10)),
      );
    } catch {
      // History is a convenience; never block the chat on persistence.
    }
  }
}

export function appendMessage(
  conversations: Conversation[],
  conversationId: string,
  message: ChatMessage,
): Conversation[] {
  const now = Date.now();
  return conversations
    .map((conversation) =>
      conversation.id === conversationId
        ? {
            ...conversation,
            updatedAt: now,
            messages: [...conversation.messages, message].slice(
              -MAX_MESSAGES_PER_CONVERSATION,
            ),
          }
        : conversation,
    )
    .sort((a, b) => b.updatedAt - a.updatedAt);
}

export function groupConversations(
  conversations: Conversation[],
): ConversationGroup[] {
  const now = new Date();
  const startOfToday = new Date(
    now.getFullYear(),
    now.getMonth(),
    now.getDate(),
  ).getTime();
  const startOfYesterday = startOfToday - 24 * 60 * 60 * 1000;
  const startOfLastWeek = startOfToday - 6 * 24 * 60 * 60 * 1000;

  const groups: ConversationGroup[] = [
    { label: "Today", items: [] },
    { label: "Yesterday", items: [] },
    { label: "Previous 7 days", items: [] },
    { label: "Older", items: [] },
  ];

  for (const conversation of conversations) {
    if (conversation.updatedAt >= startOfToday) {
      groups[0].items.push(conversation);
    } else if (conversation.updatedAt >= startOfYesterday) {
      groups[1].items.push(conversation);
    } else if (conversation.updatedAt >= startOfLastWeek) {
      groups[2].items.push(conversation);
    } else {
      groups[3].items.push(conversation);
    }
  }

  return groups.filter((group) => group.items.length > 0);
}
