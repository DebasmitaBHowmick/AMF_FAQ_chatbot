from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

# Make tests runnable regardless of where pytest is launched from.
REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# config.py validates GEMINI_MODEL at import time.
os.environ.setdefault("GEMINI_MODEL", "gemini-2.5-flash")

from apps.api.config import ALLOWED_SOURCES, ALLOWED_URLS, GEMINI_MODEL  # noqa: E402
from apps.api.main import app  # noqa: E402

client = TestClient(app)

EXPECTED_URLS = {
    "https://groww.in/mutual-funds/amc/hdfc-mutual-funds",
    "https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth",
    "https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth",
    "https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth",
    "https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth",
    "https://www.hdfcfund.com/learners-corner/beginner/how-get-capital-gain-statement-mutual-fund-schemes-india",
}


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["index_count"] >= 0
    assert body["model_loaded"] == (body["index_count"] > 0)
    assert body["corpus_date"] is None or len(body["corpus_date"]) == 10


def test_cors_allows_frontend_origin() -> None:
    response = client.get(
        "/health",
        headers={"Origin": "http://localhost:3000"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_cors_rejects_other_origin() -> None:
    response = client.get(
        "/health",
        headers={"Origin": "http://evil.example"},
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") != "http://evil.example"


def test_source_allowlist_is_exactly_six_urls() -> None:
    assert len(ALLOWED_SOURCES) == 6
    assert set(ALLOWED_URLS) == EXPECTED_URLS
    for source in ALLOWED_SOURCES:
        assert source.source_url in EXPECTED_URLS


def test_gemini_model_is_configured() -> None:
    assert GEMINI_MODEL
    assert GEMINI_MODEL != "gemini-4-hydrogen"
