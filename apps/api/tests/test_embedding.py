from __future__ import annotations

import json
from pathlib import Path

import pytest

from apps.api.config import CHUNKS_PATH
from apps.api.rag.embedding import (
    index_status,
    read_build_manifest,
    validate_metadata,
)


def test_build_manifest_matches_chunks() -> None:
    manifest = read_build_manifest()
    if manifest is None:
        pytest.skip("run scripts/build_index.py first")
    assert manifest["dimension"] == 384
    assert manifest["collection"] == "hdfc_mf_facts_v1"
    assert manifest["chunk_count"] == 72
    assert manifest["model"] == "sentence-transformers/all-MiniLM-L6-v2"
    assert len(manifest["corpus_sha256"]) == 64


def test_collection_is_populated() -> None:
    status = index_status()
    if status["index_count"] == 0:
        pytest.skip("run scripts/build_index.py first")
    assert status["index_count"] == 72
    assert status["model_loaded"] is True
    assert status["corpus_date"]


def test_query_returns_the_matching_fact_chunk() -> None:
    from apps.api.rag.embedding import embed_texts, get_collection

    if index_status()["index_count"] == 0:
        pytest.skip("run scripts/build_index.py first")
    collection = get_collection()
    vector = embed_texts(["What is the expense ratio of HDFC Large Cap Fund?"])[0]
    response = collection.query(
        query_embeddings=[vector],
        n_results=3,
        include=["documents", "metadatas", "distances"],
    )
    assert response["ids"][0][0] == "s2-hdfc-large-cap__expense_ratio"
    # Chroma cosine distance 0 == identical vector; retrieval converts to 1 - d.
    assert response["distances"][0][0] < 0.5


def test_metadata_validation_rejects_none_values() -> None:
    chunk = {
        "chunk_id": "x",
        "doc_id": "d",
        "source_url": "https://example.com",
        "source_title": "t",
        "fetched_at": "2026-12-04T00:00:00Z",
        "doc_type": "scheme",
        "chunk_type": "fact",
        "section": "Charges",
        "char_count": 3,
        "derived": False,
        "attribute": None,
        "text": "abc",
    }
    metadata = validate_metadata(chunk)
    assert "attribute" not in metadata
    assert metadata["chunk_id"] == "x"
    assert "text" not in metadata


def test_chunk_file_is_stable() -> None:
    path = Path(CHUNKS_PATH)
    if not path.exists():
        pytest.skip("run scripts/chunk.py first")
    manifest = read_build_manifest()
    if manifest is None:
        pytest.skip("run scripts/build_index.py first")
    import hashlib

    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest["corpus_sha256"]
    assert len(path.read_text(encoding="utf-8").splitlines()) == 72
