"""Phase 5 - retrieval: alias detection, filtering, hybrid rerank."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from rapidfuzz import fuzz

from apps.api.config import ALLOWED_SOURCES, ATTRIBUTE_ALIASES
from apps.api.rag.embedding import embed_texts, get_collection

TOP_K = 5
CANDIDATES = 12
MIN_SCORE = 0.35
MAX_PER_DOC = 2
DUPLICATE_COSINE = 0.95


@dataclass(slots=True)
class Detected:
    intent: str
    scheme_id: str | None
    attribute: str | None


@dataclass(slots=True)
class RetrievedChunk:
    chunk_id: str
    score: float
    cosine: float
    doc_id: str
    doc_type: str
    source_url: str
    source_title: str
    fetched_at: str
    text: str
    chunk_type: str
    section: str
    derived: bool
    scheme_id: str | None = None
    scheme_name: str | None = None
    attribute: str | None = None

    def as_search_result(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "score": round(self.score, 4),
            "derived": self.derived,
            "source_url": self.source_url,
            "text": self.text,
        }


@dataclass(slots=True)
class RetrievalResult:
    detected: Detected
    results: list[RetrievedChunk] = field(default_factory=list)
    threshold_passed: bool = False


def normalize(text: str) -> str:
    text = text.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9₹% ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _alias_table() -> list[tuple[str, str]]:
    table: list[tuple[str, str]] = []
    for source in ALLOWED_SOURCES:
        aliases = set(source.aliases)
        aliases.update(
            {
                source.scheme_id.replace("-", " "),
                source.scheme_name,
                source.source_title,
            }
        )
        if source.scheme_id == "hdfc-amc":
            aliases.update({"hdfc amc", "hdfc mf", "hdfc mutual fund"})
        for alias in aliases:
            cleaned = normalize(alias)
            if cleaned and len(cleaned) >= 4:
                table.append((cleaned, source.scheme_id))
    table.sort(key=lambda item: len(item[0]), reverse=True)
    return table


_ALIASES = _alias_table()

SCHEME_KEY_TOKENS = {
    "hdfc-large-cap": ("large", "large cap"),
    "hdfc-flexi-cap": ("flexi", "equity fund"),
    "hdfc-elss": ("elss", "tax saver"),
    "hdfc-mid-cap": ("mid", "mid cap"),
    "hdfc-amc": ("amc", "mutual fund", "mf"),
}


def detect_schemes(query: str) -> list[str]:
    text = f" {normalize(query)} "
    found: list[str] = []
    for alias, scheme_id in _ALIASES:
        if scheme_id in found:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", text):
            found.append(scheme_id)
    if found:
        return found

    # Fuzzy only when no exact alias matched, and only against the scheme's
    # distinctive tokens so "small cap" cannot drift to "mid cap".
    normalized = normalize(query)
    scores: dict[str, float] = {}
    for scheme_id, tokens in SCHEME_KEY_TOKENS.items():
        for token in tokens:
            for word in normalized.split():
                if fuzz.ratio(token, word) >= 85:
                    scores[scheme_id] = max(scores.get(scheme_id, 0.0), 85.0)
                elif token in normalized:
                    scores[scheme_id] = max(scores.get(scheme_id, 0.0), 90.0)
    return [scheme_id for scheme_id, _ in sorted(scores.items(), key=lambda x: -x[1])]


def detect_attribute(query: str) -> str | None:
    text = f" {normalize(query)} "
    best: tuple[int, str] | None = None
    for attribute, aliases in ATTRIBUTE_ALIASES.items():
        for alias in aliases:
            cleaned = normalize(alias)
            if not cleaned:
                continue
            if re.search(rf"(?<![a-z0-9]){re.escape(cleaned)}(?![a-z0-9])", text):
                if best is None or len(cleaned) > best[0]:
                    best = (len(cleaned), attribute)
    return best[1] if best else None


def detect_intent(query: str) -> str:
    lowered = normalize(query)
    statement_triggers = (
        "statement",
        "capital gain",
        "capital gains",
        "tax statement",
        "download statement",
    )
    if any(trigger in lowered for trigger in statement_triggers):
        return "statement_howto"
    return "scheme_fact"


def detect(query: str) -> Detected:
    schemes = detect_schemes(query)
    attribute = detect_attribute(query)
    intent = detect_intent(query)
    scheme_id = schemes[0] if len(schemes) == 1 else None
    if intent == "statement_howto":
        scheme_id = None
        attribute = "statement_steps"
    return Detected(intent=intent, scheme_id=scheme_id, attribute=attribute)


def _where(intent: str, scheme_id: str | None) -> dict[str, Any] | None:
    if intent == "statement_howto":
        return {"doc_type": "statement"}
    if scheme_id:
        return {"scheme_id": scheme_id}
    return None


def _jaccard(query: str, text: str) -> float:
    left = set(normalize(query).split())
    right = set(normalize(text).split())
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def _to_chunk(metadata: dict[str, Any], score: float, cosine: float, text: str) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=metadata["chunk_id"],
        score=score,
        cosine=cosine,
        doc_id=metadata["doc_id"],
        doc_type=metadata["doc_type"],
        source_url=metadata["source_url"],
        source_title=metadata["source_title"],
        fetched_at=metadata["fetched_at"],
        text=text,
        chunk_type=metadata["chunk_type"],
        section=metadata["section"],
        derived=bool(metadata.get("derived", False)),
        scheme_id=metadata.get("scheme_id"),
        scheme_name=metadata.get("scheme_name"),
        attribute=metadata.get("attribute"),
    )


def retrieve(
    query: str,
    *,
    intent: str | None = None,
    scheme_id: str | None = None,
    attribute: str | None = None,
    top_k: int = TOP_K,
) -> RetrievalResult:
    detected = detect(query)
    if intent is not None:
        detected.intent = intent
    if scheme_id is not None:
        detected.scheme_id = scheme_id
    if attribute is not None:
        detected.attribute = attribute

    where = _where(detected.intent, detected.scheme_id)
    collection = get_collection()
    vector = embed_texts([query])[0]
    response = collection.query(
        query_embeddings=[vector],
        n_results=CANDIDATES,
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    ids = response.get("ids", [[]])[0]
    documents = response.get("documents", [[]])[0]
    metadatas = response.get("metadatas", [[]])[0]
    distances = response.get("distances", [[]])[0]

    scored: list[RetrievedChunk] = []
    for chunk_id, text, metadata, distance in zip(ids, documents, metadatas, distances):
        metadata = dict(metadata or {})
        metadata.setdefault("chunk_id", chunk_id)
        cosine = max(0.0, min(1.0, 1.0 - float(distance)))
        attribute_score = 0.0
        if detected.attribute and metadata.get("attribute") == detected.attribute:
            attribute_score = 1.0
        elif (
            detected.attribute == "statement_steps"
            and metadata.get("doc_type") == "statement"
        ):
            attribute_score = 1.0 if metadata.get("chunk_type") == "steps" else 0.4
        score = (
            0.7 * cosine
            + 0.2 * attribute_score
            + 0.1 * _jaccard(query, text or "")
        )
        scored.append(_to_chunk(metadata, score, cosine, text or ""))

    scored.sort(key=lambda chunk: chunk.score, reverse=True)
    kept: list[RetrievedChunk] = []
    per_doc: dict[str, int] = {}
    for chunk in scored:
        if per_doc.get(chunk.doc_id, 0) >= MAX_PER_DOC:
            continue
        if any(
            chunk.cosine > DUPLICATE_COSINE
            and abs(chunk.cosine - other.cosine) < 0.01
            for other in kept
        ):
            continue
        kept.append(chunk)
        per_doc[chunk.doc_id] = per_doc.get(chunk.doc_id, 0) + 1
        if len(kept) >= top_k:
            break

    threshold_passed = bool(kept) and (
        kept[0].score >= MIN_SCORE
        or (
            detected.attribute is not None
            and kept[0].attribute == detected.attribute
        )
        or (detected.intent == "statement_howto" and kept[0].doc_type == "statement")
    )
    return RetrievalResult(
        detected=detected,
        results=kept,
        threshold_passed=threshold_passed,
    )
