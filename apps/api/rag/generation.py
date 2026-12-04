"""Phase 6 - generation: grounded Gemini answer + deterministic validator.

The LLM is never trusted on its own. Every answer is checked for a single
in-corpus citation, length, banned wording and numeric grounding. If anything
fails, a fixed template built from the top retrieved chunk is returned instead.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from typing import Any

from apps.api.config import (
    CHROMA_COLLECTION,
    DOCUMENTS_MANIFEST_PATH,
    GEMINI_API_KEY,
    GEMINI_MODEL,
)
from apps.api.rag.retrieval import Detected, RetrievalResult, RetrievedChunk

MAX_SENTENCES = 3
MAX_ANSWER_CHARS = 600
BANNED_ANSWER_PATTERNS = (
    r"\bshould\b",
    r"\bbest\b",
    r"\brecommend(?:ed|ation)?\b",
    r"\bguarantee(?:d)?\b",
    r"\bwill\s+(?:give|grow|rise|fall|go\s+up)\b",
    r"\boutperform\b",
    r"\bbuy\s+now\b",
    r"\bsell\b",
    r"\bhold\b",
    r"\badvice\b",
    r"\bopinion\b",
)
URL_RE = re.compile(r"https?://\S+")

SYSTEM_PROMPT = """You are a facts-only assistant for HDFC Mutual Fund schemes.

Rules:
- Answer only from the supplied context. Never use outside knowledge.
- Reply in 1 or 2 sentences, never more than 3.
- State facts plainly. No advice, opinions, predictions, recommendations or comparisons.
- Never mention returns, CAGR, XIRR, NAV, ratings, ranks or future performance.
- Use exact values from the context, including currency and percent signs.
- Name the scheme in the answer.
- Pick exactly one supporting chunk from the context.
- If the context does not contain the answer, return an empty answer and empty chunk_id.
- Return JSON only, with this shape: {"answer": "...", "chunk_id": "..."}
"""


@dataclass(slots=True)
class GeneratedAnswer:
    answer: str
    source_url: str
    source_title: str
    chunk_id: str


class GenerationUnavailable(RuntimeError):
    """Raised when Gemini cannot be called; callers fall back to templates."""


@lru_cache(maxsize=1)
def corpus_last_updated() -> str:
    """ISO date of the newest document snapshot, used for the freshness line."""
    if DOCUMENTS_MANIFEST_PATH.exists():
        try:
            manifest = json.loads(
                DOCUMENTS_MANIFEST_PATH.read_text(encoding="utf-8")
            )
            dates = [
                str(entry.get("fetched_at", ""))[:10]
                for entry in manifest.get("documents", [])
                if entry.get("fetched_at")
            ]
            if dates:
                return max(dates)
        except (json.JSONDecodeError, OSError):
            pass
    return datetime.utcnow().strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Text checks
# ---------------------------------------------------------------------------


def sentence_count(text: str) -> int:
    protected = re.sub(r"(?<=\d)\.(?=\d)", "\u0000", text)
    for abbreviation in ("Rs.", "e.g.", "i.e.", "No.", "vs."):
        protected = protected.replace(abbreviation, abbreviation[:-1] + "\u0000")
    parts = re.split(r"(?<=[.!?])\s+", protected.strip())
    return len([part for part in parts if part.strip()]) or 0


def has_banned_phrasing(text: str) -> bool:
    return any(
        re.search(pattern, text, flags=re.I) for pattern in BANNED_ANSWER_PATTERNS
    )


def _normalise_numeric(token: str) -> str:
    token = token.replace(",", "")
    if "." in token:
        token = token.rstrip("0").rstrip(".")
    return token or "0"


def _numeric_tokens(text: str) -> list[str]:
    tokens: list[str] = []
    for raw in re.findall(r"\d+(?:[.,]\d+)*", text):
        token = _normalise_numeric(raw)
        if re.fullmatch(r"(?:19|20)\d{2}", token):
            continue
        tokens.append(token)
    return tokens


def numbers_are_grounded(answer: str, context: str) -> bool:
    context_tokens = set(_numeric_tokens(context))
    return all(token in context_tokens for token in _numeric_tokens(answer))


def _single_url(answer: str) -> bool:
    return len(URL_RE.findall(answer)) <= 1


def validate_answer(
    answer: str,
    *,
    detected: Detected,
    chunk: RetrievedChunk,
    context: str,
) -> bool:
    answer = (answer or "").strip()
    if not answer or len(answer) > MAX_ANSWER_CHARS:
        return False
    if sentence_count(answer) > MAX_SENTENCES:
        return False
    if has_banned_phrasing(answer):
        return False
    if not _single_url(answer):
        return False
    if not numbers_are_grounded(answer, context):
        return False
    if chunk.doc_type == "statement" and detected.intent != "statement_howto":
        return False
    if detected.intent == "statement_howto" and chunk.doc_type != "statement":
        return False
    if detected.scheme_id and chunk.scheme_id and chunk.scheme_id != detected.scheme_id:
        return False
    return True


# ---------------------------------------------------------------------------
# Deterministic fallback templates
# ---------------------------------------------------------------------------

FACT_TEMPLATES = {
    "expense_ratio": "{scheme}'s expense ratio is {value}.",
    "exit_load": "{scheme}'s exit load is {value}.",
    "min_sip": "The minimum SIP for {scheme} is {value}.",
    "min_lumpsum": "The minimum lumpsum investment for {scheme} is {value}.",
    "risk": "{scheme} is rated {value}.",
    "benchmark": "{scheme}'s benchmark is {value}.",
    "category": "{scheme} is in the {value} category.",
    "fund_house": "{scheme} is managed by {value}.",
    "aum": "{scheme}'s assets under management are {value}.",
    "launch_date": "{scheme} was made available to investors on {value}.",
    "fund_manager": "{scheme} is managed by {value}.",
}

STOPWORDS = {
    "the",
    "a",
    "an",
    "is",
    "are",
    "of",
    "for",
    "to",
    "i",
    "my",
    "can",
    "do",
    "does",
    "how",
    "what",
    "where",
    "which",
    "get",
    "request",
    "statement",
    "mutual",
    "fund",
    "funds",
}


def _chunk_value(chunk: RetrievedChunk) -> str:
    match = re.search(r"Value:\s*(.+?)\.\s+Applies to:", chunk.text)
    if match:
        return match.group(1).strip()
    return chunk.text


def _fact_fallback(chunk: RetrievedChunk) -> str | None:
    attribute = chunk.attribute
    if not attribute:
        return None
    scheme = chunk.scheme_name or "This scheme"
    if chunk.doc_type == "amc":
        scheme = "HDFC Mutual Fund"
    value = _chunk_value(chunk)
    if attribute == "lock_in":
        if chunk.derived or value.lower().startswith("not applicable"):
            return f"{scheme} does not have a scheme-level lock-in."
        return f"The lock-in for {scheme} is {value}."
    template = FACT_TEMPLATES.get(attribute)
    if not template:
        return None
    answer = template.format(scheme=scheme, value=value)
    return answer if len(answer) <= MAX_ANSWER_CHARS else None


def _extractive_fallback(query: str, chunk: RetrievedChunk) -> str:
    text = re.sub(r"^.*?>\s*[^>]+>\s*[^.]+\.\s*", "", chunk.text)
    sentences = [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", text)
        if sentence.strip()
    ]
    if not sentences:
        return text[:MAX_ANSWER_CHARS]
    query_words = {
        word
        for word in re.findall(r"[a-z0-9]+", query.lower())
        if len(word) > 2 and word not in STOPWORDS
    }
    ranked = sorted(
        sentences,
        key=lambda sentence: len(
            query_words & set(re.findall(r"[a-z0-9]+", sentence.lower()))
        ),
        reverse=True,
    )
    chosen: list[str] = []
    for sentence in ranked:
        if len(" ".join(chosen + [sentence])) > MAX_ANSWER_CHARS:
            continue
        chosen.append(sentence)
        if len(chosen) >= 2:
            break
    return " ".join(chosen) if chosen else sentences[0][:MAX_ANSWER_CHARS]


STATEMENT_SUMMARY = (
    "You can get a capital gain statement from CAMS/KFintech, your distributor "
    "platform, the AMC website, or via CAS."
)
STATEMENT_EMAIL = (
    "You can request a capital gain statement by email from CAMS/KFintech or the "
    "AMC using the email ID registered with your investments."
)
STATEMENT_TAX = (
    "For tax filing you can get the capital gain statement from CAMS/KFintech, "
    "your distributor platform, the AMC website, or via CAS."
)


def _statement_fallback(query: str) -> str:
    lowered = query.lower()
    if "email" in lowered:
        return STATEMENT_EMAIL
    if "tax" in lowered or "itr" in lowered:
        return STATEMENT_TAX
    return STATEMENT_SUMMARY


def fallback_answer(
    query: str, detected: Detected, results: list[RetrievedChunk]
) -> GeneratedAnswer | None:
    """Render the top chunk through a fixed template; never calls an LLM."""
    if not results:
        return None
    top = results[0]
    if detected.intent == "statement_howto":
        answer = _statement_fallback(query)
    else:
        answer = _fact_fallback(top)
    if not answer:
        return None
    if sentence_count(answer) > MAX_SENTENCES:
        return None
    return GeneratedAnswer(
        answer=answer,
        source_url=top.source_url,
        source_title=top.source_title,
        chunk_id=top.chunk_id,
    )


# ---------------------------------------------------------------------------
# Gemini call
# ---------------------------------------------------------------------------


def _context_block(results: list[RetrievedChunk]) -> str:
    lines = []
    for chunk in results:
        lines.append(
            f"[{chunk.chunk_id}] {chunk.source_title} ({chunk.source_url})\n"
            f"{chunk.text}"
        )
    return "\n\n".join(lines)


def _parse_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.S)
        if not match:
            return {}
        try:
            payload = json.loads(match.group(0))
        except json.JSONDecodeError:
            return {}
    return payload if isinstance(payload, dict) else {}


def generate_with_gemini(
    query: str, detected: Detected, results: list[RetrievedChunk]
) -> tuple[str, str] | None:
    """Return (answer, chunk_id) or None when Gemini is unavailable."""
    if not GEMINI_API_KEY:
        return None
    try:
        from google import genai
        from google.genai import types
    except ImportError as error:  # pragma: no cover - install-time guard
        raise GenerationUnavailable("google-genai is not installed") from error

    prompt = (
        f"{SYSTEM_PROMPT}\n"
        f"Question: {query}\n"
        f"Detected intent: {detected.intent}\n"
        f"Detected scheme: {detected.scheme_id or 'not specified'}\n\n"
        f"Context:\n{_context_block(results)}"
    )
    client = None
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=300,
                response_mime_type="application/json",
            ),
        )
        text = getattr(response, "text", None) or ""
    except Exception:
        # One retry, then let the caller use the deterministic fallback.
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    max_output_tokens=300,
                    response_mime_type="application/json",
                ),
            )
            text = getattr(response, "text", None) or ""
        except Exception:
            return None

    payload = _parse_json(text)
    answer = str(payload.get("answer") or "").strip()
    chunk_id = str(payload.get("chunk_id") or "").strip()
    if not answer or not chunk_id:
        return None
    return answer, chunk_id


def generate_answer(
    query: str, detected: Detected, retrieval: RetrievalResult
) -> GeneratedAnswer | None:
    results = retrieval.results
    if not results:
        return None

    by_id = {chunk.chunk_id: chunk for chunk in results}
    context = "\n\n".join(chunk.text for chunk in results)

    generated = generate_with_gemini(query, detected, results)
    if generated:
        answer, chunk_id = generated
        chunk = by_id.get(chunk_id)
        if chunk and validate_answer(
            answer, detected=detected, chunk=chunk, context=context
        ):
            return GeneratedAnswer(
                answer=answer,
                source_url=chunk.source_url,
                source_title=chunk.source_title,
                chunk_id=chunk.chunk_id,
            )

    # Deterministic fallback uses only the top chunk and fixed templates.
    fallback = fallback_answer(query, detected, results)
    if fallback and validate_answer(
        fallback.answer,
        detected=detected,
        chunk=by_id[fallback.chunk_id],
        context=by_id[fallback.chunk_id].text,
    ):
        return fallback
    return None


__all__ = [
    "CHROMA_COLLECTION",
    "GeneratedAnswer",
    "corpus_last_updated",
    "fallback_answer",
    "generate_answer",
    "generate_with_gemini",
    "has_banned_phrasing",
    "numbers_are_grounded",
    "sentence_count",
    "validate_answer",
]
