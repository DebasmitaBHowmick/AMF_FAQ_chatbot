export type Intent =
  | "scheme_fact"
  | "statement_howto"
  | "advisory"
  | "performance"
  | "pii"
  | "out_of_scope"
  | "unknown";

export type ChatStatus = "answered" | "refused" | "no_answer";

export interface Source {
  title: string;
  url: string;
}

export interface ChatResponse {
  id: string;
  status: ChatStatus;
  answer: string;
  source: Source | null;
  last_updated: string;
  intent: Intent;
  scheme_id: string | null;
  disclaimer: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  answer: string;
  status: ChatStatus;
  source: Source | null;
  lastUpdated: string | null;
  intent: Intent;
}

export interface Conversation {
  id: string;
  title: string;
  createdAt: number;
  updatedAt: number;
  messages: ChatMessage[];
}

export interface CorpusDocument {
  doc_id: string;
  source_title: string;
  source_url: string;
  doc_type: string;
  fetched_at: string;
  chunk_count: number;
}

export interface CorpusInfo {
  built_at: string | null;
  chunk_count: number;
  corpus_date: string | null;
  documents: CorpusDocument[];
}
