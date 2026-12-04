from __future__ import annotations

from fastapi import APIRouter

from apps.api.models import (
    SchemeInfo,
    SchemesResponse,
)
from apps.api.config import SCHEME_SOURCES

router = APIRouter(tags=["schemes"])


@router.get("/schemes", response_model=SchemesResponse)
def schemes() -> SchemesResponse:
    return SchemesResponse(
        schemes=[
            SchemeInfo(
                scheme_id=source.scheme_id,
                name=source.scheme_name,
                aliases=list(source.aliases),
                source_url=source.source_url,
            )
            for source in SCHEME_SOURCES
        ]
    )
