"""Phase 3 - chunking: turn normalized documents into retrieval units."""

from __future__ import annotations

import json
import re
from typing import Any

from apps.api.config import (
    ATTRIBUTE_LABELS,
    CHUNKS_PATH,
    DOCUMENTS_PATH,
    STATEMENT_DOC_ID,
)

FACT_ATTRIBUTES = (
    "expense_ratio",
    "exit_load",
    "min_sip",
    "min_lumpsum",
    "lock_in",
    "risk",
    "benchmark",
    "category",
    "fund_house",
    "aum",
    "launch_date",
)

ATTRIBUTE_SECTIONS = {
    "expense_ratio": "Charges",
    "exit_load": "Charges",
    "min_sip": "Minimum investment",
    "min_lumpsum": "Minimum investment",
    "lock_in": "Lock-in",
    "risk": "Risk",
    "benchmark": "Benchmark",
    "category": "Category",
    "fund_house": "Fund house",
    "aum": "Assets",
    "launch_date": "Launch",
}

FACT_CAP = 300
PROSE_CAP = 600
STEPS_CAP = 700
PROSE_OVERLAP = 80


class ChunkingError(RuntimeError):
    """Raised when the chunk inventory violates a hard build rule."""


def slugify(value: str) -> str:
    text = value.lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text or "section"


def tokenize_sentences(text: str) -> list[str]:
    protected = re.sub(r"(?<=\d)\.(?=\d)", "\u0000", text)
    protected = protected.replace("Rs.", "Rs\u0000").replace("e.g.", "e\u0000g\u0000")
    parts = re.split(r"(?<=[.!?])\s+", protected)
    return [part.replace("\u0000", ".").strip() for part in parts if part.strip()]


def split_bounded(text: str, cap: int, overlap: int = 0, floor: int = 0) -> list[str]:
    """Split at sentence boundaries, keeping each piece under ``cap``."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    if len(text) <= cap:
        return [text]
    sentences = tokenize_sentences(text)
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if len(sentence) > cap:
            if current:
                chunks.append(current)
                current = ""
            for start in range(0, len(sentence), cap):
                chunks.append(sentence[start : start + cap])
            continue
        candidate = f"{current} {sentence}".strip()
        if len(candidate) > cap and current:
            chunks.append(current)
            prefix = current[-overlap:] if overlap else ""
            current = f"{prefix} {sentence}".strip()
        else:
            current = candidate
    if current:
        chunks.append(current)
    if floor and len(chunks) > 1:
        chunks = [chunk for chunk in chunks if len(chunk) >= floor] or chunks
    return chunks


def _breadcrumb(document: dict[str, Any], section: str) -> str:
    if document["doc_type"] == "statement":
        return f"HDFC Mutual Fund > Capital gain statement > {section}."
    if document["doc_type"] == "amc":
        return f"HDFC Mutual Fund > AMC overview > {section}."
    return f"{document['amc']} > {document['scheme_name']} > {section}."


def _fact_text(document: dict[str, Any], attribute: str, value: str) -> str:
    section = ATTRIBUTE_SECTIONS.get(attribute, "Scheme facts")
    if document["doc_type"] == "amc":
        section = "AMC overview"
    applies_to = "AMC level" if document["doc_type"] == "amc" else "Direct plan"
    detail = value
    if attribute == "lock_in" and value == "Not applicable":
        detail = "Not applicable (ELSS is the only scheme with a lock-in)"
    text = (
        f"{_breadcrumb(document, section)} Attribute: {ATTRIBUTE_LABELS[attribute]}. "
        f"Value: {detail}. Applies to: {applies_to}."
    )
    return text[:FACT_CAP]


def _base_metadata(document: dict[str, Any]) -> dict[str, Any]:
    return {
        "doc_id": document["doc_id"],
        "doc_type": document["doc_type"],
        "source_url": document["source_url"],
        "source_title": document["source_title"],
        "fetched_at": document["fetched_at"],
    }


def fact_chunks(document: dict[str, Any]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for attribute in FACT_ATTRIBUTES:
        value = document["facts"].get(attribute)
        if not value:
            continue
        derived = attribute in document.get("derived_attributes", [])
        metadata = _base_metadata(document)
        metadata.update(
            {
                "chunk_id": f"{document['doc_id']}__{attribute}",
                "chunk_type": "fact",
                "section": (
                    "AMC overview"
                    if document["doc_type"] == "amc"
                    else ATTRIBUTE_SECTIONS.get(attribute, "Scheme facts")
                ),
                "attribute": attribute,
                "derived": derived,
            }
        )
        if document["doc_type"] != "statement":
            metadata["scheme_id"] = document["scheme_id"]
            metadata["scheme_name"] = document["scheme_name"]
        if derived:
            metadata["derivation"] = "absence:no_lock_in"
        text = _fact_text(document, attribute, value)
        metadata["text"] = text
        metadata["char_count"] = len(text)
        chunks.append(metadata)
    return chunks


def prose_chunks(document: dict[str, Any]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for section in document["sections"]:
        heading = section["heading"]
        if document["doc_type"] == "statement" and re.match(r"^\d+\.", heading):
            continue
        breadcrumb = _breadcrumb(document, heading)
        available = PROSE_CAP - len(breadcrumb) - 2
        pieces = split_bounded(section["text"], available, PROSE_OVERLAP)
        slug = slugify(heading)
        for index, piece in enumerate(pieces, start=1):
            text = f"{breadcrumb} {piece}"
            if len(text) > PROSE_CAP:
                text = text[:PROSE_CAP]
            metadata = _base_metadata(document)
            metadata.update(
                {
                    "chunk_id": f"{document['doc_id']}__prose__{slug}__{index}",
                    "chunk_type": "prose",
                    "section": heading,
                    "derived": False,
                }
            )
            if document["doc_type"] != "statement":
                metadata["scheme_id"] = document["scheme_id"]
                metadata["scheme_name"] = document["scheme_name"]
            metadata["text"] = text
            metadata["char_count"] = len(text)
            chunks.append(metadata)
    return chunks


def step_chunks(document: dict[str, Any]) -> list[dict[str, Any]]:
    if document["doc_type"] != "statement":
        return []
    chunks: list[dict[str, Any]] = []
    for section in document["sections"]:
        heading = section["heading"]
        if not re.match(r"^\d+\.", heading):
            continue
        breadcrumb = _breadcrumb(document, heading)
        available = STEPS_CAP - len(breadcrumb) - 2
        pieces = split_bounded(section["text"], available, overlap=0)
        slug = slugify(re.sub(r"^\d+\.\s*", "", heading))
        for index, piece in enumerate(pieces, start=1):
            text = f"{breadcrumb} {piece}"
            if len(text) > STEPS_CAP:
                text = text[:STEPS_CAP]
            metadata = _base_metadata(document)
            metadata.update(
                {
                    "chunk_id": f"{document['doc_id']}__steps__{slug}__{index}",
                    "chunk_type": "steps",
                    "section": heading,
                    "derived": False,
                }
            )
            metadata["text"] = text
            metadata["char_count"] = len(text)
            chunks.append(metadata)
    return chunks


def enforce_volume(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep the total inside the 60-90 gate, splitting/merging prose only."""
    chunks = list(chunks)
    if len(chunks) > 90:
        prose = [chunk for chunk in chunks if chunk["chunk_type"] == "prose"]
        for left, right in zip(prose[::2], prose[1::2]):
            if (
                left["doc_id"] == right["doc_id"]
                and left["section"] == right["section"]
                and len(left["text"]) + len(right["text"]) <= PROSE_CAP
            ):
                merged = f"{left['text']} {right['text']}"
                left["text"] = merged[:PROSE_CAP]
                left["char_count"] = len(left["text"])
                chunks = [c for c in chunks if c["chunk_id"] != right["chunk_id"]]
                if len(chunks) <= 90:
                    break

    tried: set[str] = set()
    while len(chunks) < 60:
        candidates = [
            chunk
            for chunk in chunks
            if chunk["chunk_type"] == "prose"
            and len(chunk["text"]) >= 300
            and chunk["chunk_id"] not in tried
        ]
        if not candidates:
            break
        target = max(candidates, key=lambda chunk: len(chunk["text"]))
        sentences = tokenize_sentences(target["text"])
        if len(sentences) < 2:
            tried.add(target["chunk_id"])
            continue
        midpoint = max(2, len(sentences) // 2)
        first = " ".join(sentences[:midpoint])
        second = " ".join(sentences[midpoint:])
        if len(first) < 300 or len(second) < 300:
            tried.add(target["chunk_id"])
            continue
        target["text"] = first
        target["char_count"] = len(first)
        clone = dict(target)
        clone["chunk_id"] = f"{target['chunk_id']}b"
        clone["text"] = second
        clone["char_count"] = len(second)
        chunks.append(clone)

    if not 60 <= len(chunks) <= 90:
        raise ChunkingError(
            f"chunk volume {len(chunks)} is outside the 60-90 build gate"
        )
    return chunks


def build_chunks(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for document in documents:
        chunks.extend(fact_chunks(document))
        chunks.extend(prose_chunks(document))
        chunks.extend(step_chunks(document))
    chunks = enforce_volume(chunks)
    chunks.sort(key=lambda chunk: chunk["chunk_id"])

    seen: set[str] = set()
    for chunk in chunks:
        if chunk["chunk_id"] in seen:
            raise ChunkingError(f"duplicate chunk id: {chunk['chunk_id']}")
        seen.add(chunk["chunk_id"])
        if chunk["char_count"] != len(chunk["text"]):
            raise ChunkingError(f"{chunk['chunk_id']}: char_count mismatch")
        if chunk["chunk_type"] == "fact" and len(chunk["text"]) > FACT_CAP:
            raise ChunkingError(f"{chunk['chunk_id']}: fact cap exceeded")
        if chunk["chunk_type"] == "prose" and len(chunk["text"]) > PROSE_CAP:
            raise ChunkingError(f"{chunk['chunk_id']}: prose cap exceeded")
        if chunk["chunk_type"] == "steps" and len(chunk["text"]) > STEPS_CAP:
            raise ChunkingError(f"{chunk['chunk_id']}: steps cap exceeded")
        if chunk["doc_type"] == "statement":
            for forbidden in ("scheme_id", "scheme_name", "attribute"):
                if forbidden in chunk:
                    raise ChunkingError(
                        f"{chunk['chunk_id']}: statement chunk has {forbidden}"
                    )
    return chunks


def read_documents(path=DOCUMENTS_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        raise ChunkingError(f"{path} not found; run scripts/load.py first")
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_chunks(chunks: list[dict[str, Any]], path=CHUNKS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(chunk, ensure_ascii=False, sort_keys=True) for chunk in chunks]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
