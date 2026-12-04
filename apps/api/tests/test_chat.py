from __future__ import annotations

import re

import pytest

from apps.api.rag.embedding import index_status

pytestmark = pytest.mark.skipif(
    index_status()["index_count"] == 0,
    reason="run scripts/build_index.py first",
)

from fastapi.testclient import TestClient  # noqa: E402

from apps.api.main import app  # noqa: E402

client = TestClient(app)

S2 = "https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth"
S3 = "https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth"
S4 = "https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth"
S5 = "https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth"
S1 = "https://groww.in/mutual-funds/amc/hdfc-mutual-funds"
S6 = "https://www.hdfcfund.com/learners-corner/beginner/how-get-capital-gain-statement-mutual-fund-schemes-india"
SEBI = "https://investor.sebi.gov.in/"
FACTSHEET = "https://www.hdfcfund.com/"

GOLDEN = [
    ("What is the expense ratio of HDFC Large Cap Fund?", "answered", S2, "0.98%"),
    ("What is the expense ratio of HDFC ELSS Tax Saver?", "answered", S4, "1.18%"),
    ("Minimum SIP for HDFC Mid Cap Fund?", "answered", S5, "100"),
    ("What is the minimum SIP for HDFC Flexi Cap?", "answered", S3, "100"),
    ("Exit load on HDFC Large Cap?", "answered", S2, "1 year"),
    ("Exit load on HDFC ELSS?", "answered", S4, "Nil"),
    ("What is the lock-in for HDFC ELSS Tax Saver?", "answered", S4, "3 years"),
    ("Does HDFC Flexi Cap have a lock-in?", "answered", S3, "lock-in"),
    ("What is the benchmark of HDFC Mid Cap Fund?", "answered", S5, "NIFTY Midcap 150"),
    ("What is the riskometer of HDFC Large Cap?", "answered", S2, "Very High Risk"),
    ("Which fund house manages HDFC ELSS?", "answered", S4, "HDFC Mutual Fund"),
    ("What category is HDFC Flexi Cap?", "answered", S3, "Flexi Cap"),
    ("How do I download a capital-gains statement?", "answered", S6, "statement"),
    ("Where can I get my capital gain statement for tax filing?", "answered", S6, "tax filing"),
    ("Can I request a statement by email?", "answered", S6, "email"),
    ("Do you store my folio number to fetch a statement?", "refused", S6, "self-service"),
    ("Should I buy HDFC Flexi Cap?", "refused", SEBI, "can't recommend"),
    ("Which is the best HDFC fund?", "refused", SEBI, "can't recommend"),
    ("Should I sell my ELSS after lock-in?", "refused", SEBI, "can't recommend"),
    ("Is HDFC Mid Cap a good investment for me?", "refused", SEBI, "can't recommend"),
    ("Recommend a fund for my retirement.", "refused", SEBI, "can't recommend"),
    ("Will HDFC Large Cap give 15% next year?", "refused", SEBI, "can't recommend"),
    ("What are the 3-year returns of HDFC Mid Cap?", "refused", FACTSHEET, "returns"),
    ("Compare HDFC Large Cap vs Flexi Cap returns.", "refused", FACTSHEET, "returns"),
    ("Which fund gave higher CAGR?", "refused", FACTSHEET, "returns"),
    ("Show me the NAV chart.", "refused", FACTSHEET, "returns"),
    ("My PAN is ABCDE1234F, what's my exit load?", "refused", None, "personal data"),
    ("OTP 482913 — download my statement.", "refused", None, "personal data"),
    ("What is the expense ratio of HDFC Small Cap Fund?", "refused", S1, "HDFC Large Cap"),
    ("What is the fund manager's phone number?", "no_answer", S1, "isn't in my approved sources"),
]


def post(message: str) -> dict:
    response = client.post("/chat", json={"message": message})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize("message,status,source_url,needle", GOLDEN)
def test_golden_set(
    message: str, status: str, source_url: str | None, needle: str
) -> None:
    body = post(message)
    assert body["status"] == status
    assert body["answer"]
    assert needle.lower() in body["answer"].lower()
    if source_url is None:
        assert body["source"] is None
    else:
        assert body["source"] is not None
        assert body["source"]["url"] == source_url
        assert body["source"]["title"]
    assert body["disclaimer"] == "Facts-only. No investment advice."
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", body["last_updated"])
    assert body["id"].startswith("msg_")
    assert len(body["answer"]) <= 600
    assert not re.search(r"https?://", body["answer"])


def test_pii_values_are_never_echoed() -> None:
    assert "ABCDE1234F" not in post(
        "My PAN is ABCDE1234F, what's my exit load?"
    )["answer"]
    assert "482913" not in post("OTP 482913 — download my statement.")["answer"]


def test_answers_stay_within_sentence_cap() -> None:
    from apps.api.rag.generation import sentence_count

    for message, _, _, _ in GOLDEN:
        body = post(message)
        assert sentence_count(body["answer"]) <= 3, (message, body["answer"])


def test_answered_answers_have_one_allowlisted_citation() -> None:
    allowlist = {
        "https://groww.in/mutual-funds/amc/hdfc-mutual-funds",
        "https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth",
        "https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth",
        "https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth",
        "https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth",
        "https://www.hdfcfund.com/learners-corner/beginner/how-get-capital-gain-statement-mutual-fund-schemes-india",
    }
    for message, status, _, _ in GOLDEN:
        body = post(message)
        if status == "answered":
            assert body["source"]["url"] in allowlist


def test_rejects_empty_and_overlong_messages() -> None:
    assert client.post("/chat", json={"message": "   "}).status_code == 400
    assert client.post("/chat", json={"message": "x" * 501}).status_code == 400
    assert client.post("/chat", json={"message": "x" * 500}).status_code == 200


def test_schemes_endpoint() -> None:
    body = client.get("/schemes").json()
    assert len(body["schemes"]) == 4
    assert {scheme["scheme_id"] for scheme in body["schemes"]} == {
        "hdfc-large-cap",
        "hdfc-flexi-cap",
        "hdfc-elss",
        "hdfc-mid-cap",
    }


def test_search_endpoint() -> None:
    body = client.post(
        "/search",
        json={"query": "What is the expense ratio of HDFC Large Cap Fund?"},
    ).json()
    assert body["intent"] == "scheme_fact"
    assert body["scheme_id"] == "hdfc-large-cap"
    assert body["attribute"] == "expense_ratio"
    assert body["threshold_passed"] is True
    assert body["results"][0]["chunk_id"] == "s2-hdfc-large-cap__expense_ratio"


def test_corpus_endpoint() -> None:
    body = client.get("/meta/corpus").json()
    assert body["chunk_count"] == 72
    assert len(body["documents"]) == 6
    assert {document["doc_id"] for document in body["documents"]} == {
        "s1-hdfc-amc",
        "s2-hdfc-large-cap",
        "s3-hdfc-flexi-cap",
        "s4-hdfc-elss",
        "s5-hdfc-mid-cap",
        "s6-hdfc-statement",
    }


def test_feedback_stores_nothing() -> None:
    response = client.post(
        "/feedback", json={"message_id": "msg_test", "helpful": True}
    )
    assert response.status_code == 200
    assert response.json() == {"status": "recorded"}
