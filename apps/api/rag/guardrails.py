"""Phase 6 - guardrails: PII, advice, performance, scope, contacts."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from apps.api.config import (
    HDFC_FACTSHEET_URL,
    SEBI_EDUCATION_URL,
    STATEMENT_DOC_ID,
)
from apps.api.rag.retrieval import detect_schemes

PII_COPY = (
    "Please don't share PAN, Aadhaar, account or folio numbers, OTPs, emails or "
    "phone numbers — I can't process personal data. Ask me a scheme fact instead."
)
ADVISORY_COPY = (
    "I can share factual scheme information, but I can't recommend whether to buy, "
    "hold or sell. For investor education, see SEBI's investor education portal."
)
PERFORMANCE_COPY = (
    "I don't provide or compare returns. You can review the scheme's official "
    "factsheet for performance data."
)
OUT_OF_SCOPE_COPY = (
    "I can only answer factual questions about HDFC Large Cap, HDFC Flexi Cap, "
    "HDFC ELSS Tax Saver and HDFC Mid Cap funds. You can see the full HDFC Mutual "
    "Fund range here."
)
UNKNOWN_COPY = (
    "That detail isn't in my approved sources for this scheme. The official scheme "
    "page has the latest information."
)
DATA_HANDLING_COPY = (
    "I don't store folio numbers, PAN, Aadhaar, OTPs, emails or phone numbers; "
    "statements are self-service via CAMS/KFintech or the AMC."
)

PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.I)
AADHAAR_RE = re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", re.I)
PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{9}(?!\d)")
OTP_RE = re.compile(
    r"(?:\botp\b|one[\s-]?time\s+password|verification\s+code).{0,24}\b\d{4,8}\b"
    r"|\b\d{4,8}\b.{0,24}(?:\botp\b|one[\s-]?time\s+password|verification\s+code)",
    re.I,
)
ACCOUNT_RE = re.compile(
    r"\b(?:account|folio|client\s*id|arn)\b[^\d]{0,20}\d{6,20}\b",
    re.I,
)

ADVISORY_PATTERNS = (
    r"\b(?:should|shall|ought)\b",
    r"\b(?:best|recommend|recommendation|suggest|advice|advise)\b",
    r"\bgood\s+(?:investment|fund|option|idea)\b",
    r"\bworth\s+(?:investing|buying|it)\b",
    r"\b(?:can|should|shall)\s+(?:i|we)\s+(?:buy|sell|hold)\b",
    r"\bretirement\b",
    r"\bwill\b.{0,40}\b(?:give|return|go\s+up|rise|fall)\b",
)

PERFORMANCE_PATTERNS = (
    r"\breturns?\b",
    r"\bcagr\b",
    r"\bxirr\b",
    r"\bnav\b",
    r"\bperformance\b",
    r"\bcompar(?:e|ison|ing)\b",
    r"\boutperform\b",
    r"\btop\s+funds?\b",
    r"\b(?:rating|rank|ranking)\b",
    r"\b(?:1|3|5|10)[\s-]?year\b",
    r"\bprofit\b",
)

CONTACT_PATTERNS = (
    r"\bphone\s+number\b",
    r"\bemail\s+address\b",
    r"\bcontact\s+(?:details?|number|info|information)\b",
    r"\bcustomer\s+care\b",
    r"\bhelpline\b",
    r"\bpostal\s+address\b",
    r"\bregistrar\s+contact\b",
    r"\bgrievance\b",
)

DATA_HANDLING_PATTERNS = (
    r"\b(?:store|save|persist|retain|keep|collect|upload|share|send|need)\b",
)
DATA_HANDLING_OBJECTS = (
    r"\b(?:folio|account|pan|aadhaar|statement|personal\s+data)\b",
)


@dataclass(slots=True)
class GuardrailDecision:
    route: str
    intent: str
    status: str
    answer: str
    source_url: str | None
    source_title: str | None
    scheme_id: str | None = None
    matched: str | None = None


def has_pii(message: str) -> bool:
    return any(
        pattern.search(message)
        for pattern in (
            PAN_RE,
            AADHAAR_RE,
            EMAIL_RE,
            PHONE_RE,
            OTP_RE,
            ACCOUNT_RE,
        )
    )


def _matches(message: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, message, re.I) for pattern in patterns)


def _statement_source() -> tuple[str, str]:
    from apps.api.config import ALLOWED_SOURCES

    source = next(s for s in ALLOWED_SOURCES if s.doc_id == STATEMENT_DOC_ID)
    return source.source_url, source.source_title


def _amc_source() -> tuple[str, str]:
    from apps.api.config import ALLOWED_SOURCES

    source = next(s for s in ALLOWED_SOURCES if s.scheme_id == "hdfc-amc")
    return source.source_url, source.source_title


def _unsupported_fund_named(message: str) -> bool:
    if detect_schemes(message):
        return False
    return bool(
        re.search(
            r"\bhdfc\b[\w\s&.-]{0,40}\b(?:fund|scheme)\b", message, re.I
        )
    )


def apply_guardrails(message: str) -> GuardrailDecision | None:
    """Return a refusal decision, or None when the request may continue."""
    if has_pii(message):
        return GuardrailDecision(
            route="pii",
            intent="pii",
            status="refused",
            answer=PII_COPY,
            source_url=None,
            source_title=None,
            matched="pii",
        )

    if _matches(message, DATA_HANDLING_PATTERNS) and _matches(
        message, DATA_HANDLING_OBJECTS
    ):
        url, title = _statement_source()
        return GuardrailDecision(
            route="data_handling",
            intent="statement_howto",
            status="refused",
            answer=DATA_HANDLING_COPY,
            source_url=url,
            source_title=title,
            matched="data_handling",
        )

    if _matches(message, ADVISORY_PATTERNS):
        return GuardrailDecision(
            route="advisory",
            intent="advisory",
            status="refused",
            answer=ADVISORY_COPY,
            source_url=SEBI_EDUCATION_URL,
            source_title="SEBI investor education",
            matched="advisory",
        )

    if _matches(message, PERFORMANCE_PATTERNS):
        return GuardrailDecision(
            route="performance",
            intent="performance",
            status="refused",
            answer=PERFORMANCE_COPY,
            source_url=HDFC_FACTSHEET_URL,
            source_title="HDFC Mutual Fund factsheet",
            matched="performance",
        )

    if _unsupported_fund_named(message):
        url, title = _amc_source()
        return GuardrailDecision(
            route="out_of_scope",
            intent="out_of_scope",
            status="refused",
            answer=OUT_OF_SCOPE_COPY,
            source_url=url,
            source_title=title,
            matched="out_of_scope",
        )

    if _matches(message, CONTACT_PATTERNS):
        schemes = detect_schemes(message)
        url, title = _amc_source()
        scheme_id = None
        if schemes:
            from apps.api.config import ALLOWED_SOURCES

            scheme_id = schemes[0]
            source = next(s for s in ALLOWED_SOURCES if s.scheme_id == scheme_id)
            url, title = source.source_url, source.source_title
        return GuardrailDecision(
            route="contact",
            intent="unknown",
            status="no_answer",
            answer=UNKNOWN_COPY,
            source_url=url,
            source_title=title,
            scheme_id=scheme_id,
            matched="contact",
        )

    schemes = detect_schemes(message)
    if len(schemes) > 1:
        url, title = _amc_source()
        return GuardrailDecision(
            route="multi_scheme",
            intent="unknown",
            status="no_answer",
            answer=UNKNOWN_COPY,
            source_url=url,
            source_title=title,
            matched="multi_scheme",
        )

    return None
