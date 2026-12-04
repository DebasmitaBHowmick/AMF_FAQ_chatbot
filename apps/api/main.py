from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.config import FRONTEND_ORIGIN
from apps.api.routers import meta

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
