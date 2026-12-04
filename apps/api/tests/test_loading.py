from __future__ import annotations

import json
from pathlib import Path

import pytest

from apps.api.config import ALLOWED_SOURCES, CORE_FACTS
from apps.api.rag.loading import (
    LoadError,
    extract_document,
    format_lock_in,
    indian_number,
    inr,
    normalize_exit_load,
    title_risk,
)

SCHEME = next(s for s in ALLOWED_SOURCES if s.doc_id == "s2-hdfc-large-cap")
ELSS = next(s for s in ALLOWED_SOURCES if s.doc_id == "s4-hdfc-elss")


def scheme_html(**overrides: object) -> bytes:
    payload = {
        "scheme_name": "HDFC Large Cap Fund – Direct Growth",
        "category": "Equity",
        "sub_category": "Large Cap",
        "expense_ratio": "0.98",
        "min_sip_investment": 100,
        "min_investment_amount": 100,
        "exit_load": "Exit load of 1% if redeemed within 1 year",
        "lock_in": {},
        "benchmark_name": "NIFTY 100 Total Return Index",
        "aum": 37466.30,
        "launch_date": "01-Jan-2013",
        "description": "The scheme seeks long-term capital appreciation.",
        "fund_manager_details": [
            {"person_name": "Rahul Baijal"},
            {"person_name": "Dhruv Muchhal"},
        ],
        "fund_house": "HDFC Mutual Fund",
    }
    payload.update(overrides)
    next_data = {
        "props": {
            "pageProps": {
                "mfServerSideData": payload,
            }
        }
    }
    return (
        "<html><body>"
        f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(next_data)}</script>'
        "<main><h1>HDFC Large Cap Fund</h1>"
        "<p>HDFC Large Cap Fund is rated Very High risk.</p>"
        "<p>The scheme was made available to investors on 10 Dec 1999.</p>"
        "</main></body></html>"
    ).encode("utf-8")


def test_indian_number_grouping() -> None:
    assert indian_number(933671.13933074) == "9,33,671.14"
    assert indian_number(37466.3) == "37,466.30"
    assert indian_number(100, 0) == "100"
    assert inr(100) == "₹100"
    assert inr(37466.3, " Cr") == "₹37,466.30 Cr"


def test_exit_load_and_lock_in_normalisation() -> None:
    assert normalize_exit_load("Exit load of Nil") == "Nil"
    assert normalize_exit_load("Exit load of 1% if redeemed within 1 year") == (
        "1% if redeemed within 1 year"
    )
    assert format_lock_in({"years": 3, "months": 0, "days": 0}) == "3 years"
    assert format_lock_in({}) is None


def test_risk_title_case() -> None:
    assert title_risk("very high") == "Very High Risk"


def test_scheme_extraction_uses_structured_values() -> None:
    document = extract_document(
        SCHEME, scheme_html(), "2026-12-04T00:00:00Z", "sha"
    )
    facts = document["facts"]
    assert facts["expense_ratio"] == "0.98%"
    assert facts["min_sip"] == "₹100"
    assert facts["min_lumpsum"] == "₹100"
    assert facts["exit_load"] == "1% if redeemed within 1 year"
    assert facts["benchmark"] == "NIFTY 100 Total Return Index"
    assert facts["risk"] == "Very High Risk"
    assert facts["launch_date"] == "10 Dec 1999"
    assert facts["fund_manager"] == "Rahul Baijal, Dhruv Muchhal"
    assert facts["category"] == "Equity – Large Cap"
    assert facts["aum"] == "₹37,466.30 Cr"
    assert facts["lock_in"] == "Not applicable"
    assert document["derived_attributes"] == ["lock_in"]
    assert all(facts[key] for key in CORE_FACTS)


def test_elss_keeps_three_year_lock_in() -> None:
    document = extract_document(
        ELSS,
        scheme_html(
            lock_in={"years": 3, "months": 0, "days": 0},
            exit_load="Exit load of Nil",
            min_sip_investment=500,
            min_investment_amount=500,
        ),
        "2026-12-04T00:00:00Z",
        "sha",
    )
    assert document["facts"]["lock_in"] == "3 years"
    assert document["facts"]["exit_load"] == "Nil"
    assert document["facts"]["min_sip"] == "₹500"
    assert document["derived_attributes"] == []


def test_non_elss_with_reported_lock_in_is_rejected() -> None:
    with pytest.raises(LoadError, match="unexpected lock-in"):
        extract_document(
            SCHEME,
            scheme_html(lock_in={"years": 3}),
            "2026-12-04T00:00:00Z",
            "sha",
        )


def test_generated_documents_are_complete() -> None:
    path = Path("data/processed/documents.jsonl")
    if not path.exists():
        pytest.skip("run scripts/load.py first")
    documents = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(documents) == 6
    assert {doc["doc_id"] for doc in documents} == {
        source.doc_id for source in ALLOWED_SOURCES
    }
    for document in documents:
        assert document["source_url"] in {s.source_url for s in ALLOWED_SOURCES}
        assert sum(len(section["text"]) for section in document["sections"]) > 300
    statement = next(d for d in documents if d["doc_type"] == "statement")
    joined = " ".join(section["text"] for section in statement["sections"]).lower()
    assert "capital gain statement" in joined
    assert "@" not in joined
