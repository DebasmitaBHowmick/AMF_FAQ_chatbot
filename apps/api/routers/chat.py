from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException

from apps.api.config import ALLOWED_SOURCES, DISCLAIMER
from apps.api.models import (
    ChatRequest,
    ChatResponse,
    SourceRef,
)
from apps.api.rag.generation import (
    corpus_last_updated,
    generate_answer,
)
from apps.api.rag.guardrails import (
    UNKNOWN_COPY,
    GuardrailDecision,
    apply_guardrails,
)
from apps.api.rag.retrieval import RetrievalResult, retrieve

router = APIRouter(tags=["chat"])

MAX_MESSAGE_CHARS = 500


def _message_id() -> str:
    return f"msg_{uuid.uuid4().hex[:16]}"


def _source_for_scheme(scheme_id: str | None) -> tuple[str, str]:
    if scheme_id:
        for source in ALLOWED_SOURCES:
            if source.scheme_id == scheme_id:
                return source.source_url, source.source_title
    source = next(s for s in ALLOWED_SOURCES if s.scheme_id == "hdfc-amc")
    return source.source_url, source.source_title


def _from_guardrail(decision: GuardrailDecision) -> ChatResponse:
    return ChatResponse(
        id=_message_id(),
        status=decision.status,  # type: ignore[arg-type]
        answer=decision.answer,
        source=(
            SourceRef(title=decision.source_title, url=decision.source_url)
            if decision.source_url and decision.source_title
            else None
        ),
        last_updated=corpus_last_updated(),
        intent=decision.intent,  # type: ignore[arg-type]
        scheme_id=decision.scheme_id,
        disclaimer=DISCLAIMER,
    )


def _no_answer(retrieval: RetrievalResult, scheme_id: str | None) -> ChatResponse:
    url, title = _source_for_scheme(scheme_id)
    return ChatResponse(
        id=_message_id(),
        status="no_answer",
        answer=UNKNOWN_COPY,
        source=SourceRef(title=title, url=url),
        last_updated=corpus_last_updated(),
        intent="unknown",
        scheme_id=scheme_id,
        disclaimer=DISCLAIMER,
    )


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    message = request.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    if len(message) > MAX_MESSAGE_CHARS:
        raise HTTPException(
            status_code=400,
            detail=f"Message must be {MAX_MESSAGE_CHARS} characters or fewer.",
        )

    decision = apply_guardrails(message)
    if decision is not None:
        return _from_guardrail(decision)

    retrieval = retrieve(message)
    detected = retrieval.detected

    if not retrieval.threshold_passed:
        return _no_answer(retrieval, detected.scheme_id)

    if detected.intent == "scheme_fact":
        if not detected.scheme_id:
            return _no_answer(retrieval, None)
        top = retrieval.results[0]
        if detected.attribute is None and top.score < 0.5:
            return _no_answer(retrieval, detected.scheme_id)
        if detected.attribute and top.attribute != detected.attribute:
            return _no_answer(retrieval, detected.scheme_id)

    generated = generate_answer(message, detected, retrieval)
    if generated is None:
        return _no_answer(retrieval, detected.scheme_id)

    chunk = next(
        (
            result
            for result in retrieval.results
            if result.chunk_id == generated.chunk_id
        ),
        None,
    )
    scheme_id = detected.scheme_id or (chunk.scheme_id if chunk else None)

    return ChatResponse(
        id=_message_id(),
        status="answered",
        answer=generated.answer,
        source=SourceRef(title=generated.source_title, url=generated.source_url),
        last_updated=corpus_last_updated(),
        intent=detected.intent,  # type: ignore[arg-type]
        scheme_id=scheme_id,
        disclaimer=DISCLAIMER,
    )


__all__ = ["chat", "router"]
