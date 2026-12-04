from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]

# Load once at import. Environment variables already present in the process win.
load_dotenv(REPO_ROOT / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "").strip()
if not GEMINI_MODEL:
    raise RuntimeError("GEMINI_MODEL must be set (see .env.example)")

CHROMA_DIR = Path(os.getenv("CHROMA_DIR", "./data/chroma"))
if not CHROMA_DIR.is_absolute():
    CHROMA_DIR = REPO_ROOT / CHROMA_DIR

CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "hdfc_mf_facts_v1")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000").rstrip("/")
# Link target for performance refusals only; never fetched or indexed.
HDFC_FACTSHEET_URL = (
    os.getenv("HDFC_FACTSHEET_URL", "").strip() or "https://www.hdfcfund.com/"
)
SEBI_EDUCATION_URL = "https://investor.sebi.gov.in/"
FRONTEND_ORIGIN = "http://localhost:3000"

DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DOCUMENTS_PATH = PROCESSED_DIR / "documents.jsonl"
DOCUMENTS_MANIFEST_PATH = PROCESSED_DIR / "manifest.json"
CHUNKS_PATH = PROCESSED_DIR / "chunks.jsonl"
BUILD_MANIFEST_PATH = CHROMA_DIR / "build_manifest.json"
DISCLAIMER = "Facts-only. No investment advice."

STATEMENT_DOC_ID = "s6-hdfc-statement"

# PRD "core-10" facts used by the loading gate.
CORE_FACTS: tuple[str, ...] = (
    "expense_ratio",
    "exit_load",
    "min_sip",
    "min_lumpsum",
    "lock_in",
    "risk",
    "benchmark",
    "category",
    "fund_house",
    "aum",
)

# Attribute dictionary shared by chunking and retrieval (architecture 6.4).
ATTRIBUTE_LABELS: dict[str, str] = {
    "expense_ratio": "Expense ratio",
    "exit_load": "Exit load",
    "min_sip": "Minimum SIP",
    "min_lumpsum": "Minimum lumpsum",
    "lock_in": "Lock-in",
    "risk": "Riskometer",
    "benchmark": "Benchmark",
    "category": "Category",
    "fund_house": "Fund house",
    "aum": "AUM",
    "launch_date": "Launch date",
    "fund_manager": "Fund manager",
    "objective": "Investment objective",
    "statement_steps": "Capital gain statement steps",
}

ATTRIBUTE_ALIASES: dict[str, tuple[str, ...]] = {
    "expense_ratio": (
        "expense ratio",
        "expense",
        "ter",
        "total expense ratio",
        "fees",
        "charges",
    ),
    "exit_load": ("exit load", "redemption fee", "early exit", "exit charge"),
    "min_sip": (
        "minimum sip",
        "min sip",
        "sip amount",
        "monthly minimum",
        "minimum monthly",
    ),
    "min_lumpsum": (
        "minimum lumpsum",
        "minimum investment",
        "lumpsum",
        "one time minimum",
        "one-time minimum",
    ),
    "lock_in": ("lock-in", "lock in", "lockin", "holding period", "lock in period"),
    "risk": ("riskometer", "risk level", "risk rating", "how risky", "risk"),
    "benchmark": ("benchmark", "index tracked", "compared against", "tracks"),
    "category": ("category", "fund type", "scheme type"),
    "fund_house": ("fund house", "amc", "asset management company"),
    "aum": ("aum", "fund size", "assets under management", "asset size"),
    "launch_date": ("launch date", "inception", "when launched", "launched"),
    "fund_manager": ("fund manager", "who manages", "managed by"),
    "objective": ("objective", "what does the scheme do", "mandate"),
    "statement_steps": (
        "capital gain statement",
        "capital gains statement",
        "capital-gains statement",
        "download statement",
        "tax statement",
    ),
}


@dataclass(frozen=True, slots=True)
class SourceSpec:
    doc_id: str
    scheme_id: str
    scheme_name: str
    amc: str
    doc_type: str
    source_url: str
    source_title: str
    transport: str
    aliases: tuple[str, ...] = ()


# The only six URLs permitted anywhere in the product. Tests assert set equality.
ALLOWED_SOURCES: tuple[SourceSpec, ...] = (
    SourceSpec(
        doc_id="s1-hdfc-amc",
        scheme_id="hdfc-amc",
        scheme_name="HDFC Mutual Fund (AMC level)",
        amc="HDFC Mutual Fund",
        doc_type="amc",
        source_url="https://groww.in/mutual-funds/amc/hdfc-mutual-funds",
        source_title="HDFC Mutual Fund",
        transport="http",
    ),
    SourceSpec(
        doc_id="s2-hdfc-large-cap",
        scheme_id="hdfc-large-cap",
        scheme_name="HDFC Large Cap Fund – Direct Growth",
        amc="HDFC Mutual Fund",
        doc_type="scheme",
        source_url="https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth",
        source_title="HDFC Large Cap Fund Direct Growth",
        transport="http",
        aliases=("HDFC Large Cap", "Large Cap Fund", "HDFC Top 100"),
    ),
    SourceSpec(
        doc_id="s3-hdfc-flexi-cap",
        scheme_id="hdfc-flexi-cap",
        scheme_name="HDFC Flexi Cap Fund – Direct Plan Growth",
        amc="HDFC Mutual Fund",
        doc_type="scheme",
        source_url="https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth",
        source_title="HDFC Flexi Cap Direct Plan Growth",
        transport="http",
        aliases=("HDFC Flexi Cap", "Flexi Cap", "HDFC Equity Fund"),
    ),
    SourceSpec(
        doc_id="s4-hdfc-elss",
        scheme_id="hdfc-elss",
        scheme_name="HDFC ELSS Tax Saver Fund – Direct Plan Growth",
        amc="HDFC Mutual Fund",
        doc_type="scheme",
        source_url="https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth",
        source_title="HDFC ELSS Tax Saver Fund Direct Plan Growth",
        transport="http",
        aliases=("HDFC ELSS", "ELSS Tax Saver", "Tax Saver Fund"),
    ),
    SourceSpec(
        doc_id="s5-hdfc-mid-cap",
        scheme_id="hdfc-mid-cap",
        scheme_name="HDFC Mid Cap Fund – Direct Growth",
        amc="HDFC Mutual Fund",
        doc_type="scheme",
        source_url="https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth",
        source_title="HDFC Mid Cap Fund Direct Growth",
        transport="http",
        aliases=("HDFC Mid Cap", "Mid Cap Fund", "HDFC Mid-Cap Opportunities"),
    ),
    SourceSpec(
        doc_id="s6-hdfc-statement",
        scheme_id="hdfc-amc",
        scheme_name="Capital gain statement",
        amc="HDFC Mutual Fund",
        doc_type="statement",
        source_url="https://www.hdfcfund.com/learners-corner/beginner/how-get-capital-gain-statement-mutual-fund-schemes-india",
        source_title="How to Get a Capital Gain Statement for Mutual Fund Schemes in India",
        transport="browser",
    ),
)

ALLOWED_URLS: frozenset[str] = frozenset(s.source_url for s in ALLOWED_SOURCES)

# The four user-facing schemes. The AMC (S1) is a supporting source, not a chip.
SCHEME_SOURCES: tuple[SourceSpec, ...] = tuple(
    s for s in ALLOWED_SOURCES if s.doc_type == "scheme"
)
