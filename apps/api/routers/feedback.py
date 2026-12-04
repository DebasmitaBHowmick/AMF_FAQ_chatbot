from __future__ import annotations

from fastapi import APIRouter

from apps.api.models import FeedbackRequest, FeedbackResponse

router = APIRouter(tags=["feedback"])


@router.post("/feedback", response_model=FeedbackResponse)
def feedback(request: FeedbackRequest) -> FeedbackResponse:
    # Deliberately stores nothing: no message text, no session, no user id.
    return FeedbackResponse()
