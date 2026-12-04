# INDmoney MF Facts Assistant

A facts-only FAQ assistant for **HDFC Mutual Fund** schemes, built as a demo. It answers expense ratio, exit load, minimum SIP, ELSS lock-in, riskometer, benchmark and capital-gains-statement questions from a small allowlisted corpus, with one source link per answer. No investment advice.

> **Status:** Phase 0 complete (runnable scaffold). Next: Phase 2 — Loading.

## Documents

| File | Purpose |
|---|---|
| [`problemstatement.txt`](./problemstatement.txt) | Original brief, kept as the source of record |
| [`prd.md`](./prd.md) | Full product spec, RAG stage plan, policies, phases, eval set |
| [`docs/architecture.md`](./docs/architecture.md) | Runtime/ingestion design, data contracts, guardrails, ADRs |
| [`docs/implementation.md`](./docs/implementation.md) | Phase-by-phase build plan, file-level tasks, gates, evidence |

## Scope at a glance

- **AMC:** HDFC Mutual Fund
- **Schemes:** HDFC Large Cap, HDFC Flexi Cap, HDFC ELSS Tax Saver, HDFC Mid Cap (all Direct Growth)
- **Sources:** the five supplied Groww pages + one HDFC Mutual Fund page covering capital-gains statements
- **Stack:** Next.js 15 + Tailwind (UI) · FastAPI (API) · all-MiniLM-L6-v2 (embeddings) · ChromaDB (vector store) · Gemini 2.5 Flash (answers)

## RAG stages → phases

| Stage | Phase | Key artifact |
|---|---|---|
| Loading | P2 | `data/processed/documents.jsonl` |
| Chunking | P3 | `data/processed/chunks.jsonl` |
| Embedding | P4 | `data/chroma/` |
| Retrieval | P5 | `POST /search` |
| Generation | P6 | `POST /chat` |
| UI | P7 | `apps/web/` |

Each phase has an acceptance gate in `prd.md` §11.

## Source note

The brief mandates the five Groww URLs, so they are the source of record even though the product carries INDmoney branding. Groww is an independent distributor, not the AMC; the UI labels citations by domain and does not imply affiliation. One official HDFC MF page is added for statement-download coverage, which the Groww pages do not contain.

## Getting started

Phase 0 ships the shell only: a black-canvas UI and a FastAPI health check. Question answering lands in later phases.

**Prerequisites**

- Python 3.12 in `apps/api/.venv` (created in Phase 0)
- Node 24 / npm 11
- `.env` copied from `.env.example`; Phase 0 does not need a Gemini key, but Phase 6 will.

**API** (terminal 1)

```powershell
.\apps\api\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --reload --port 8000
```

Check `http://localhost:8000/health` → `{"status":"ok","model_loaded":false,"index_count":0,"corpus_date":null}`.

**Web** (terminal 2)

```powershell
cd apps\web
npm.cmd run dev
```

Open `http://localhost:3000`.

**Tests**

```powershell
.\apps\api\.venv\Scripts\python.exe -m pytest
```

### Environment notes

- Node 24 / npm 11 are installed. If PowerShell blocks `npm.ps1`, use `npm.cmd`.
- Python 3.14 is the system default; the API venv uses Python 3.12 because ChromaDB/torch wheels are most reliable there.
- `www.hdfcfund.com` returns 403 to plain HTTP clients; the loader uses headless Chromium for that one page.
- `/health` is the only route in Phase 0. CORS allows exactly `http://localhost:3000`.
