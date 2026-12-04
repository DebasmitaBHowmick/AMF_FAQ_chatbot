from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.config import FRONTEND_ORIGIN
from apps.api.routers import chat, corpus, feedback, meta, schemes, search

app = FastAPI(
    title="INDmoney MF Facts API",
    version="0.0.1",
    description="Facts-only HDFC Mutual Fund FAQ API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(meta.router)
app.include_router(chat.router)
app.include_router(schemes.router)
app.include_router(search.router)
app.include_router(corpus.router)
app.include_router(feedback.router)
