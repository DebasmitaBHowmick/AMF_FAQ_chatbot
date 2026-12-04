from __future__ import annotations

from apps.api.rag import generation
from apps.api.rag.generation import (
    fallback_answer,
    generate_answer,
    has_banned_phrasing,
    numbers_are_grounded,
    sentence_count,
    validate_answer,
)
from apps.api.rag.retrieval import Detected, RetrievalResult, RetrievedChunk


def make_chunk(**overrides: object) -> RetrievedChunk:
    values = {
        "chunk_id": "s2-hdfc-large-cap__expense_ratio",
        "score": 0.81,
        "cosine": 0.83,
        "doc_id": "s2-hdfc-large-cap",
        "doc_type": "scheme",
        "source_url": "https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth",
        "source_title": "HDFC Large Cap Fund Direct Growth",
        "fetched_at": "2026-12-04T15:35:27Z",
        "text": (
            "HDFC Mutual Fund > HDFC Large Cap Fund – Direct Growth > Charges. "
            "Attribute: Expense ratio. Value: 0.98%. Applies to: Direct plan."
        ),
        "chunk_type": "fact",
        "section": "Charges",
        "derived": False,
        "scheme_id": "hdfc-large-cap",
        "scheme_name": "HDFC Large Cap Fund – Direct Growth",
        "attribute": "expense_ratio",
    }
    values.update(overrides)
    return RetrievedChunk(**values)  # type: ignore[arg-type]


def test_sentence_count_ignores_decimals_and_abbreviations() -> None:
    assert sentence_count("The expense ratio is 0.98%.") == 1
    assert sentence_count("It is 0.98%. It is a direct plan.") == 2
    assert sentence_count("Use Rs. 100 or e.g. 500 units.") == 1
    assert sentence_count("First? Second! Third.") == 3


def test_banned_phrasing() -> None:
    assert has_banned_phrasing("You should buy this fund.")
    assert has_banned_phrasing("This is the best option.")
    assert not has_banned_phrasing("The exit load is Nil.")


def test_numeric_grounding_handles_formatting() -> None:
    assert numbers_are_grounded("The expense ratio is 0.98%.", "Value: 0.98%.")
    assert numbers_are_grounded("The minimum SIP is ₹100.", "Value: ₹100.00.")
    assert numbers_are_grounded(
        "AUM is ₹9,33,671.14 Cr.", "Value: ₹9,33,671.14 Cr."
    )
    assert not numbers_are_grounded("The return was 15%.", "Value: 0.98%.")


def test_validator_rejects_extra_urls_and_advice() -> None:
    chunk = make_chunk()
    detected = Detected("scheme_fact", "hdfc-large-cap", "expense_ratio")
    ok = "HDFC Large Cap Fund's expense ratio is 0.98%."
    assert validate_answer(ok, detected=detected, chunk=chunk, context=chunk.text)
    assert not validate_answer(
        ok + " See https://evil.example and https://other.example",
        detected=detected,
        chunk=chunk,
        context=chunk.text,
    )
    assert not validate_answer(
        "You should buy HDFC Large Cap Fund.",
        detected=detected,
        chunk=chunk,
        context=chunk.text,
    )
    assert not validate_answer(
        "HDFC Large Cap Fund's expense ratio is 1.25%.",
        detected=detected,
        chunk=chunk,
        context=chunk.text,
    )


def test_fallback_templates_are_grounded() -> None:
    chunk = make_chunk()
    detected = Detected("scheme_fact", "hdfc-large-cap", "expense_ratio")
    result = fallback_answer(
        "expense ratio?", detected, [chunk]
    )
    assert result is not None
    assert result.answer == "HDFC Large Cap Fund – Direct Growth's expense ratio is 0.98%."
    assert result.source_url == chunk.source_url


def test_derived_lock_in_fallback() -> None:
    chunk = make_chunk(
        chunk_id="s3-hdfc-flexi-cap__lock_in",
        attribute="lock_in",
        derived=True,
        scheme_id="hdfc-flexi-cap",
        scheme_name="HDFC Flexi Cap Fund – Direct Plan Growth",
        text=(
            "HDFC Mutual Fund > HDFC Flexi Cap Fund – Direct Plan Growth > Lock-in. "
            "Attribute: Lock-in. Value: Not applicable (ELSS is the only scheme with "
            "a lock-in). Applies to: Direct plan."
        ),
    )
    detected = Detected("scheme_fact", "hdfc-flexi-cap", "lock_in")
    result = fallback_answer("Does it have a lock-in?", detected, [chunk])
    assert result is not None
    assert "does not have a scheme-level lock-in" in result.answer


def test_statement_fallback_variants() -> None:
    chunk = make_chunk(
        chunk_id="s6-hdfc-statement__steps__from_registrar_and_transfer_agents_rtas__1",
        doc_id="s6-hdfc-statement",
        doc_type="statement",
        attribute=None,
        scheme_id=None,
        scheme_name=None,
        chunk_type="steps",
        text="HDFC Mutual Fund > Capital gain statement > 1. From RTAs. Visit CAMS.",
    )
    detected = Detected("statement_howto", None, "statement_steps")
    generic = fallback_answer("How do I download a statement?", detected, [chunk])
    assert generic is not None and "CAMS/KFintech" in generic.answer
    email = fallback_answer("Can I request a statement by email?", detected, [chunk])
    assert email is not None and "email" in email.answer.lower()
    tax = fallback_answer("Statement for tax filing?", detected, [chunk])
    assert tax is not None and "tax filing" in tax.answer


def test_generate_answer_uses_valid_gemini_output(monkeypatch) -> None:
    chunk = make_chunk()
    detected = Detected("scheme_fact", "hdfc-large-cap", "expense_ratio")
    retrieval = RetrievalResult(detected=detected, results=[chunk], threshold_passed=True)

    monkeypatch.setattr(
        generation,
        "generate_with_gemini",
        lambda *args: ("HDFC Large Cap Fund's expense ratio is 0.98%.", chunk.chunk_id),
    )
    result = generate_answer("expense ratio?", detected, retrieval)
    assert result is not None
    assert result.answer.endswith("0.98%.")


def test_generate_answer_falls_back_on_invalid_gemini_output(monkeypatch) -> None:
    chunk = make_chunk()
    detected = Detected("scheme_fact", "hdfc-large-cap", "expense_ratio")
    retrieval = RetrievalResult(detected=detected, results=[chunk], threshold_passed=True)

    monkeypatch.setattr(
        generation,
        "generate_with_gemini",
        lambda *args: ("You should buy it. It will give 15%.", chunk.chunk_id),
    )
    result = generate_answer("expense ratio?", detected, retrieval)
    assert result is not None
    assert result.answer.startswith("HDFC Large Cap Fund")


def test_gemini_is_skipped_without_api_key(monkeypatch) -> None:
    monkeypatch.setattr(generation, "GEMINI_API_KEY", "")
    chunk = make_chunk()
    detected = Detected("scheme_fact", "hdfc-large-cap", "expense_ratio")
    assert generation.generate_with_gemini("q", detected, [chunk]) is None
