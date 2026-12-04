from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Intent = Literal[
    "scheme_fact",
    "statement_howto",
    "advisory",
    "performance",
    "pii",
    "out_of_scope",
    "unknown",
]
Status = Literal["answered", "refused", "no_answer"]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool = False
    index_count: int = 0
    corpus_date: str | None = None


class SourceRef(BaseModel):
    title: str
    url: str


class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    id: str
    status: Status
    answer: str
    source: SourceRef | None
    last_updated: str
    intent: Intent
    scheme_id: str | None = None
    disclaimer: str = "Facts-only. No investment advice."


class SchemeInfo(BaseModel):
    scheme_id: str
    name: str
    aliases: list[str] = Field(default_factory=list)
    source_url: str


class SchemesResponse(BaseModel):
    schemes: list[SchemeInfo]


class SearchRequest(BaseModel):
    query: str
    top_k: int = Field(default=5, ge=1, le=12)


class SearchResult(BaseModel):
    chunk_id: str
    score: float
    cosine: float
    doc_id: str
    doc_type: str
    source_title: str
    source_url: str
    text: str
    chunk_type: str
    attribute: str | None = None
    scheme_id: str | None = None
    derived: bool = False


class SearchResponse(BaseModel):
    query: str
    intent: str
    scheme_id: str | None
    attribute: str | None
    threshold_passed: bool
    results: list[SearchResult]


class CorpusDocument(BaseModel):
    doc_id: str
    source_title: str
    source_url: str
    doc_type: str
    fetched_at: str
    chunk_count: int


class CorpusResponse(BaseModel):
    built_at: str | None
    chunk_count: int
    corpus_date: str | None
    documents: list[CorpusDocument]


class FeedbackRequest(BaseModel):
    message_id: str
    helpful: bool


class FeedbackResponse(BaseModel):
    status: str = "recorded"
