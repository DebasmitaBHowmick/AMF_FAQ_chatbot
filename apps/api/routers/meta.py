from __future__ import annotations

from fastapi import APIRouter, Response

from apps.api.models import HealthResponse
from apps.api.rag.embedding import index_status

router = APIRouter(tags=["meta"])


@router.get("/health", response_model=HealthResponse)
def health(response: Response) -> HealthResponse:
    response.headers["Cache-Control"] = "no-store"
    status = index_status()
    return HealthResponse(
        status="ok",
        model_loaded=bool(status["model_loaded"]),
        index_count=int(status["index_count"]),
        corpus_date=status["corpus_date"],
    )
