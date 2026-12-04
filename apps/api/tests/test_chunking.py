from __future__ import annotations

import json
from pathlib import Path

import pytest

from apps.api.rag.chunking import ChunkingError, enforce_volume, slugify, split_bounded


def load_chunks() -> list[dict]:
    path = Path("data/processed/chunks.jsonl")
    if not path.exists():
        pytest.skip("run scripts/chunk.py first")
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_slugify() -> None:
    assert slugify("What is a Capital Gain Statement?") == (
        "what_is_a_capital_gain_statement"
    )
    assert slugify("1. From RTAs") == "1_from_rtas"


def test_split_bounded_respects_cap() -> None:
    text = "First sentence. " * 100
    pieces = split_bounded(text, 200)
    assert pieces
    assert all(len(piece) <= 200 for piece in pieces)
    assert " ".join(pieces).startswith("First sentence.")


def test_enforce_volume_rejects_tiny_inventory() -> None:
    with pytest.raises(ChunkingError, match="60-90"):
        enforce_volume([])


def test_chunk_inventory_gate() -> None:
    chunks = load_chunks()
    assert 60 <= len(chunks) <= 90
    ids = [chunk["chunk_id"] for chunk in chunks]
    assert len(ids) == len(set(ids))

    fact = [chunk for chunk in chunks if chunk["chunk_type"] == "fact"]
    prose = [chunk for chunk in chunks if chunk["chunk_type"] == "prose"]
    steps = [chunk for chunk in chunks if chunk["chunk_type"] == "steps"]
    assert len(fact) == 48
    assert len(steps) == 4
    assert len(prose) >= 15

    for chunk in fact:
        assert len(chunk["text"]) <= 300
        assert "Attribute:" in chunk["text"]
        assert "Value:" in chunk["text"]
        assert "Applies to:" in chunk["text"]
    for chunk in prose:
        assert len(chunk["text"]) <= 600
        assert " > " in chunk["text"]
    for chunk in steps:
        assert len(chunk["text"]) <= 700
        assert "Capital gain statement" in chunk["text"]


def test_statement_chunks_omit_scheme_metadata() -> None:
    for chunk in load_chunks():
        if chunk["doc_type"] == "statement":
            assert "scheme_id" not in chunk
            assert "scheme_name" not in chunk
            assert "attribute" not in chunk
        else:
            assert chunk["scheme_id"]
            assert chunk["scheme_name"]


def test_lock_in_derivation_is_tagged() -> None:
    chunks = {chunk["chunk_id"]: chunk for chunk in load_chunks()}
    for scheme in ("s2-hdfc-large-cap", "s3-hdfc-flexi-cap", "s5-hdfc-mid-cap"):
        chunk = chunks[f"{scheme}__lock_in"]
        assert chunk["derived"] is True
        assert chunk["derivation"] == "absence:no_lock_in"
        assert "Not applicable" in chunk["text"]
    elss = chunks["s4-hdfc-elss__lock_in"]
    assert elss["derived"] is False
    assert "3 years" in elss["text"]
    assert "derivation" not in elss


def test_chunk_metadata_is_allowlisted() -> None:
    urls = {
        "https://groww.in/mutual-funds/amc/hdfc-mutual-funds",
        "https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth",
        "https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth",
        "https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth",
        "https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth",
        "https://www.hdfcfund.com/learners-corner/beginner/how-get-capital-gain-statement-mutual-fund-schemes-india",
    }
    for chunk in load_chunks():
        assert chunk["source_url"] in urls
        assert chunk["fetched_at"]
        assert chunk["char_count"] == len(chunk["text"])
