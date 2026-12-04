from __future__ import annotations

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool = False
    index_count: int = 0
    corpus_date: str | None = None
