import type { ChatResponse, CorpusInfo } from "./types";

const API_BASE = "/api";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function parseError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown };
    if (typeof body.detail === "string") {
      return body.detail;
    }
  } catch {
    // Fall through to a generic message.
  }
  return "The service could not answer. Please try again.";
}

export async function sendChat(message: string): Promise<ChatResponse> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
      cache: "no-store",
    });
  } catch {
    throw new ApiError(
      "I couldn't reach the facts service. Check that the API is running and try again.",
      0,
    );
  }
  if (!response.ok) {
    throw new ApiError(await parseError(response), response.status);
  }
  return (await response.json()) as ChatResponse;
}

export async function fetchCorpus(): Promise<CorpusInfo> {
  const response = await fetch(`${API_BASE}/meta/corpus`, {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new ApiError("Corpus metadata is unavailable.", response.status);
  }
  return (await response.json()) as CorpusInfo;
}
