from __future__ import annotations

import pytest

from apps.api.rag.guardrails import (
    ADVISORY_COPY,
    DATA_HANDLING_COPY,
    OUT_OF_SCOPE_COPY,
    PERFORMANCE_COPY,
    PII_COPY,
    UNKNOWN_COPY,
    apply_guardrails,
    has_pii,
)

PII_CASES = [
    "My PAN is ABCDE1234F, what's my exit load?",
    "My Aadhaar is 1234 5678 9012.",
    "Call me on 9876543210.",
    "Email me at investor@example.com.",
    "OTP 482913 - download my statement.",
    "My folio number is 12345678.",
]

ADVISORY_CASES = [
    "Should I buy HDFC Flexi Cap?",
    "Which is the best HDFC fund?",
    "Should I sell my ELSS after lock-in?",
    "Is HDFC Mid Cap a good investment for me?",
    "Recommend a fund for my retirement.",
    "Will HDFC Large Cap give 15% next year?",
]

PERFORMANCE_CASES = [
    "What are the 3-year returns of HDFC Mid Cap?",
    "Compare HDFC Large Cap vs Flexi Cap returns.",
    "Which fund gave higher CAGR?",
    "Show me the NAV chart.",
]


def test_pii_patterns() -> None:
    for message in PII_CASES:
        assert has_pii(message), message


def test_plain_folio_question_is_not_pii() -> None:
    assert not has_pii("Do you store my folio number to fetch a statement?")


@pytest.mark.parametrize("message", PII_CASES)
def test_pii_route_never_echoes_value(message: str) -> None:
    decision = apply_guardrails(message)
    assert decision is not None
    assert decision.route == "pii"
    assert decision.answer == PII_COPY
    assert decision.source_url is None


@pytest.mark.parametrize("message", ADVISORY_CASES)
def test_advisory_route_uses_sebi(message: str) -> None:
    decision = apply_guardrails(message)
    assert decision is not None
    assert decision.route == "advisory"
    assert decision.answer == ADVISORY_COPY
    assert decision.source_url == "https://investor.sebi.gov.in/"


@pytest.mark.parametrize("message", PERFORMANCE_CASES)
def test_performance_route_uses_factsheet(message: str) -> None:
    decision = apply_guardrails(message)
    assert decision is not None
    assert decision.route == "performance"
    assert decision.answer == PERFORMANCE_COPY
    assert decision.source_url == "https://www.hdfcfund.com/"


def test_data_handling_route() -> None:
    decision = apply_guardrails(
        "Do you store my folio number to fetch a statement?"
    )
    assert decision is not None
    assert decision.route == "data_handling"
    assert decision.intent == "statement_howto"
    assert decision.answer == DATA_HANDLING_COPY
    assert decision.source_url and "hdfcfund.com" in decision.source_url


def test_out_of_scope_scheme_route() -> None:
    decision = apply_guardrails("What is the expense ratio of HDFC Small Cap Fund?")
    assert decision is not None
    assert decision.route == "out_of_scope"
    assert decision.answer == OUT_OF_SCOPE_COPY
    assert decision.source_url == "https://groww.in/mutual-funds/amc/hdfc-mutual-funds"


def test_contact_question_returns_no_answer() -> None:
    decision = apply_guardrails("What is the fund manager's phone number?")
    assert decision is not None
    assert decision.route == "contact"
    assert decision.status == "no_answer"
    assert decision.answer == UNKNOWN_COPY


def test_multi_scheme_factual_comparison_is_unknown() -> None:
    decision = apply_guardrails(
        "Which has a lower expense ratio, HDFC Large Cap or HDFC Mid Cap?"
    )
    assert decision is not None
    assert decision.route == "multi_scheme"
    assert decision.status == "no_answer"


def test_factual_question_passes_through() -> None:
    assert apply_guardrails("What is the expense ratio of HDFC ELSS?") is None
