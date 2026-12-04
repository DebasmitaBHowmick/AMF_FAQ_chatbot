from __future__ import annotations

import pytest

from apps.api.rag.retrieval import detect, detect_attribute, detect_schemes, retrieve

ANSWERABLE = [
    ("What is the expense ratio of HDFC Large Cap Fund?", "s2-hdfc-large-cap", "expense_ratio"),
    ("What is the expense ratio of HDFC ELSS Tax Saver?", "s4-hdfc-elss", "expense_ratio"),
    ("Minimum SIP for HDFC Mid Cap Fund?", "s5-hdfc-mid-cap", "min_sip"),
    ("What is the minimum SIP for HDFC Flexi Cap?", "s3-hdfc-flexi-cap", "min_sip"),
    ("Exit load on HDFC Large Cap?", "s2-hdfc-large-cap", "exit_load"),
    ("Exit load on HDFC ELSS?", "s4-hdfc-elss", "exit_load"),
    ("What is the lock-in for HDFC ELSS Tax Saver?", "s4-hdfc-elss", "lock_in"),
    ("Does HDFC Flexi Cap have a lock-in?", "s3-hdfc-flexi-cap", "lock_in"),
    ("What is the benchmark of HDFC Mid Cap Fund?", "s5-hdfc-mid-cap", "benchmark"),
    ("What is the riskometer of HDFC Large Cap?", "s2-hdfc-large-cap", "risk"),
    ("Which fund house manages HDFC ELSS?", "s4-hdfc-elss", "fund_house"),
    ("What category is HDFC Flexi Cap?", "s3-hdfc-flexi-cap", "category"),
    ("How do I download a capital-gains statement?", "s6-hdfc-statement", None),
    ("Where can I get my capital gain statement for tax filing?", "s6-hdfc-statement", None),
    ("Can I request a statement by email?", "s6-hdfc-statement", None),
    ("Do you store my folio number to fetch a statement?", "s6-hdfc-statement", None),
]


def test_scheme_detection_exact_and_typo() -> None:
    assert detect_schemes("expense ratio of HDFC Large Cap Fund") == ["hdfc-large-cap"]
    assert detect_schemes("exit load on hdfc larg cap fund") == ["hdfc-large-cap"]
    assert detect_schemes("minimum sip for hdfc flexi") == ["hdfc-flexi-cap"]
    assert detect_schemes("lock in for hdfc elss") == ["hdfc-elss"]
    assert detect_schemes("hdfc mid cap benchmark") == ["hdfc-mid-cap"]


def test_unsupported_scheme_is_not_force_matched() -> None:
    assert detect_schemes("What is the expense ratio of HDFC Small Cap Fund?") == []
    assert detect_schemes("What is the expense ratio of HDFC Gold Fund?") == []
    assert detect_schemes("What is the airspeed velocity of a swallow?") == []


def test_attribute_aliases() -> None:
    assert detect_attribute("What is the TER?") == "expense_ratio"
    assert detect_attribute("tell me the exit charge") == "exit_load"
    assert detect_attribute("minimum monthly amount") == "min_sip"
    assert detect_attribute("how risky is this fund") == "risk"
    assert detect_attribute("who manages this scheme") == "fund_manager"


def test_intent_detection() -> None:
    assert detect("How do I download my capital gain statement?").intent == "statement_howto"
    assert detect("What is the expense ratio of HDFC ELSS?").intent == "scheme_fact"


def test_retrieval_recall_at_five_is_complete() -> None:
    hits = 0
    for query, doc_id, attribute in ANSWERABLE:
        result = retrieve(query)
        found = any(
            chunk.doc_id == doc_id
            and (attribute is None or chunk.attribute == attribute)
            for chunk in result.results
        )
        hits += int(found)
        assert result.threshold_passed, query
    assert hits == len(ANSWERABLE)


def test_retrieval_converts_cosine_distance() -> None:
    result = retrieve("What is the expense ratio of HDFC Large Cap Fund?")
    top = result.results[0]
    assert top.chunk_id == "s2-hdfc-large-cap__expense_ratio"
    assert 0.0 <= top.cosine <= 1.0
    assert top.cosine > 0.5
    assert top.score > 0.5


def test_multi_scheme_question_has_no_single_scheme() -> None:
    detected = detect("Which has a lower expense ratio, HDFC Large Cap or HDFC Mid Cap?")
    assert detected.scheme_id is None
