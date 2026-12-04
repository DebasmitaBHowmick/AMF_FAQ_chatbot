from __future__ import annotations

import json
from collections import Counter

from fastapi import APIRouter

from apps.api.config import CHUNKS_PATH, DOCUMENTS_MANIFEST_PATH
from apps.api.models import CorpusDocument, CorpusResponse
from apps.api.rag.embedding import read_build_manifest

router = APIRouter(tags=["meta"])


@router.get("/meta/corpus", response_model=CorpusResponse)
def corpus() -> CorpusResponse:
    documents_manifest = {}
    if DOCUMENTS_MANIFEST_PATH.exists():
        try:
            documents_manifest = json.loads(
                DOCUMENTS_MANIFEST_PATH.read_text(encoding="utf-8")
            )
        except json.JSONDecodeError:
            documents_manifest = {}
    build_manifest = read_build_manifest() or {}

    counts: Counter[str] = Counter()
    if CHUNKS_PATH.exists():
        for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            counts[json.loads(line)["doc_id"]] += 1

    entries = documents_manifest.get("documents", [])
    documents = [
        CorpusDocument(
            doc_id=entry["doc_id"],
            source_title=entry.get("source_title", entry["doc_id"]),
            source_url=entry.get("url", ""),
            doc_type=entry.get("doc_type", ""),
            fetched_at=entry.get("fetched_at", ""),
            chunk_count=counts.get(entry["doc_id"], 0),
        )
        for entry in entries
    ]
    return CorpusResponse(
        built_at=build_manifest.get("built_at"),
        chunk_count=build_manifest.get("chunk_count", sum(counts.values())),
        corpus_date=(
            str(build_manifest.get("built_at"))[:10]
            if build_manifest.get("built_at")
            else None
        ),
        documents=documents,
    )
