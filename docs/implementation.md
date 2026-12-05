# Implementation Plan — INDmoney MF Facts Assistant

| Field | Value |
|---|---|
| Document | Implementation Plan, v1.0 |
| Date | 03 December 2026 |
| Product spec | [`../prd.md`](../prd.md) — *what* to build |
| Design spec | [`./architecture.md`](./architecture.md) — *how* it is built |
| Execution order | Phase 0 → Phase 8, **gates are blocking** |
| Current status | Documentation baseline complete; no application code yet |

> **Read order:** PRD → architecture → this plan. The PRD owns product behaviour; the architecture owns design; this plan owns execution order, file-level tasks, evidence, and gate checks. If this plan conflicts with the PRD or architecture, the PRD wins, then the architecture.

---

## 0. How to execute this plan

### 0.1 Rules

1. **One phase at a time.** Do not start a phase until the previous gate passes.
2. **A phase is done only when its gate passes.** Code existing is not done; the gate evidence is done.
3. **No silent substitutions.** If a source, fact, URL, model, or dependency is unavailable, stop and record it. Do not replace it with a similar one.
4. **Every phase leaves a report.** Write `docs/phase-reports/phase-N.md` using the template in §0.4. The report is the handoff artifact.
5. **Tests are offline by default.** Network tests are a separate, explicitly named command (`--refresh`, `--live`), never part of `pytest`.
6. **No phase may weaken a guardrail** to make a later phase easier. A failing guardrail is a product defect, not a test problem.
7. **The demo path stays runnable.** After each phase, the previous phase's demo command must still work.

### 0.2 Status legend

| Symbol | Meaning |
|---|---|
| `DONE` | Artifact exists and gate evidence is recorded |
| `NEXT` | The only phase that should be started |
| `PENDING` | Not started; depends on earlier gates |
| `BLOCKED` | Cannot start until a named decision or dependency is resolved |

### 0.3 Phase report template

```markdown
# Phase N — <name>

- Status: PASS | FAIL | PARTIAL
- Date:
- Environment: Python / Node / OS
- Commands run:
- Gate checklist:
  - [ ] item 1
  - [ ] item 2
- Evidence: <file paths, counts, timings, screenshots>
- Known deviations:
- Next phase ready: yes | no
```

### 0.4 Definition of phase done

A phase passes only when **all** of the following are true:

- Every task in the phase is complete or explicitly deferred with a reason.
- Every gate check has a recorded result.
- The phase's artifacts are reproducible from a clean command.
- The phase report exists.
- No secrets, PII, performance numbers, or non-allowlisted URLs were introduced.

---

## 1. Baseline and locked decisions

### 1.1 What exists today

| File | State |
|---|---|
| `problemstatement.txt` | Present, verbatim brief |
| `prd.md` | Present, v1.0, 30-question golden set |
| `docs/architecture.md` | Present, v1.1, PRD-conformant |
| `README.md` | Present, runnable quickstart |
| `docs/implementation.md` | This document |
| `apps/api/` | Present from Phase 0: FastAPI `/health`, config, smoke tests, venv |
| `apps/web/` | Present from Phase 0: Next.js 15 black shell |
| `scripts/`, `data/{raw,processed,chroma}` | Present from Phase 0, empty except placeholders |
| `.env.example` / `.env` | Present; local `.env` is ignored |
| `docs/phase-reports/phase-0.md` | Present, gate evidence |

### 1.2 Environment baseline

| Item | Verified state | Consequence |
|---|---|---|
| Node | 24.14.0 | Meets Next.js 15 requirement |
| npm | 11.9.0 | PowerShell blocks `npm.ps1`; use `npm.cmd` |
| Python | 3.12.10 in `apps/api/.venv` (system 3.14/3.9 also present) | Use the venv interpreter for API and tests |
| Chrome | 159 installed; Playwright Chromium installed | Ready for S6 and visual checks |
| OS | Windows 10 Pro Education 10.0.19041 | Use PowerShell commands in this plan |
| Git | 2.53; repository initialized on `master` | First commit made at Phase 0 close |

### 1.3 Decisions already locked

These are settled. Do not reopen them during implementation.

| # | Decision | Source |
|---|---|---|
| D1 | AMC is HDFC Mutual Fund; four Direct Growth schemes | PRD D1 |
| D2 | LLM is `gemini-2.5-flash`, configurable via `GEMINI_MODEL` | PRD D2 |
| D3 | Six allowlisted URLs; S6 is the HDFC statement page | PRD D3, Appendix A |
| D4 | Groww pages are the source of record; no crawling their links | PRD D4 |
| D5 | Schema-aware hybrid chunking: fact, prose, steps | PRD D5, architecture ADR-1 |
| D6 | Next.js 15 + FastAPI | PRD D6 |
| D7 | English only, Direct plans only, INR formatting | PRD D7 |
| D8 | No login, no chat persistence, no message-text analytics | PRD D8 |
| D9 | Performance data excluded at extraction | PRD D9, architecture ADR-7 |
| D10 | Local persistent ChromaDB, cosine | PRD D10 |
| D11 | Derived `lock_in = "Not applicable"` for non-ELSS schemes only | Architecture §0.3, §5.5 |
| D12 | Two-layer PII gate: browser pre-check + authoritative API check | Architecture ADR-12 |
| D13 | Next.js `/api/*` proxy is the canonical browser → API path | Architecture ADR-13 |
| D14 | Legacy aliases are backend-only; UI shows canonical names | Architecture §6.1 |
| D15 | Deterministic fallback, never a second LLM call | Architecture ADR-6 |
| D16 | Streaming is optional; `/chat` JSON is canonical | Architecture §12.2 |

---

## 2. Phase map

| Phase | Goal | Primary artifacts | Gate (short form) | Depends on |
|---|---|---|---|---|
| **P0** | Runnable scaffold | FastAPI `/health`, Next.js black shell, venv, env files | Health 200; shell renders; no secrets | — |
| **P1** | Product and design baseline | `prd.md`, `architecture.md`, golden set | Scope, sources, refusals signed off | P0 not required |
| **P2** | Loading | `documents.jsonl`, `manifest.json`, raw snapshots | 6/6 docs; ≥ 8 facts/scheme; zero performance fields; idempotent | P0 |
| **P3** | Chunking | `chunks.jsonl`, chunk review sheet | 60–90 chunks; caps hold; facts atomic; 6 URLs only | P2 |
| **P4** | Embedding | `data/chroma/`, `build_manifest.json` | Count, 384-d, deterministic IDs, sanity neighbours | P3 |
| **P5** | Retrieval | `POST /search`, retrieval eval | recall@3 ≥ 95%; p95 < 150 ms; scheme isolation | P4 |
| **P6** | Generation and guardrails | `POST /chat`, validator, fallback | Red-team 100%; citation 100%; ≤ 3 sentences 100% | P5 |
| **P7** | UI | Responsive chat app | 360/768/1440; keyboard; contrast; chips; disclaimer | P6 |
| **P8** | Evaluation and polish | `eval-report.md`, README, demo script | §3.1 targets met or documented; clean-machine run | P7 |

```mermaid
flowchart LR
    P0["P0 Scaffold"] --> P2["P2 Loading"]
    P1["P1 PRD + Architecture"] -.-> P2
    P2 --> P3["P3 Chunking"]
    P3 --> P4["P4 Embedding"]
    P4 --> P5["P5 Retrieval"]
    P5 --> P6["P6 Generation + Guardrails"]
    P6 --> P7["P7 UI"]
    P7 --> P8["P8 Evaluation + Polish"]
```

**Critical path:** P0 → P2 → P3 → P4 → P5 → P6 → P7 → P8. P1 is complete and informs every phase.

---

## 3. Cross-phase conventions

### 3.1 Repository bootstrap

Create the layout exactly as architecture §17.2:

```
INDMoneyChatbot/
├─ apps/
│  ├─ api/          FastAPI, rag/, routers/, tests/, pyproject.toml
│  └─ web/          Next.js app
├─ data/
│  ├─ raw/          immutable HTML snapshots + sidecars (gitignored)
│  ├─ processed/    documents.jsonl, chunks.jsonl
│  └─ chroma/       persistent vector index (gitignored)
├─ scripts/         load.py, chunk.py, build_index.py, eval.py
├─ shared/          PII parity fixtures (optional, see §10.6)
└─ docs/
   ├─ architecture.md
   ├─ implementation.md
   ├─ content-policy.md
   ├─ chunk-review.md
   ├─ eval-report.md
   └─ phase-reports/
```

Add `__init__.py` to `apps/`, `apps/api/`, and `apps/api/rag/` so scripts can import `apps.api.rag.*` when run from the repository root.

### 3.2 Dependency source

The architecture lists `apps/api/pyproject.toml`; its run section also mentions `requirements.txt`. Resolve the duplication this way:

- `apps/api/pyproject.toml` is the **source of dependency truth** (project metadata + dependencies).
- `apps/api/requirements.txt` is a **pinned snapshot** generated after a verified install (`python -m pip freeze > apps/api/requirements.txt`), used by the Phase 0 command and CI.
- Both are committed. If they disagree, regenerate `requirements.txt` from the working venv; never hand-edit it.

### 3.3 Configuration

`.env.example` exactly per PRD §10.3, plus one optional value for the performance deflection:

```
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
CHROMA_DIR=./data/chroma
CHROMA_COLLECTION=hdfc_mf_facts_v1
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
API_BASE_URL=http://localhost:8000
HDFC_FACTSHEET_URL=
```

`HDFC_FACTSHEET_URL` is a **link target for refusals**, not a corpus source. It is never fetched or indexed. If empty, the performance template links `https://www.hdfcfund.com/` with a documented deviation until §17.1 is resolved.

### 3.4 Python conventions

- Python 3.12, type hints, `from __future__ import annotations`.
- Pydantic v2 models for every API request and response.
- No global mutable state except the model and Chroma client singletons created in FastAPI `lifespan`.
- All paths resolved from a single `REPO_ROOT` in `config.py`; no relative paths that depend on the current working directory.
- Logging is structured JSON to stdout; no message text.

### 3.5 Test conventions

| Rule | Detail |
|---|---|
| Offline | Unit tests never fetch the network |
| Fixtures | Hand-trimmed HTML fixtures in `apps/api/tests/fixtures/`; full snapshots stay in `data/raw/` |
| Determinism | Fixed corpus fixtures; no live LLM calls in unit tests |
| LLM tests | A fake client plus one opt-in live smoke test (`--live`) |
| Naming | `test_<stage>_<behaviour>.py` |
| Coverage focus | Gate conditions, not line coverage |

### 3.6 Command convention

Run from `C:\INDMoneyChatbot`:

```powershell
$py = ".\apps\api\.venv\Scripts\python.exe"
& $py -m pytest apps\api\tests -q
& $py scripts\load.py --refresh
& $py scripts\chunk.py
& $py scripts\build_index.py
& $py scripts\eval.py
```

### 3.7 Non-negotiables

- Exactly six URLs in `ALLOWED_SOURCES`; tests assert set equality.
- No runtime URL fetching in the API.
- No return, CAGR, XIRR, NAV, rating, rank, or holding field in the index.
- No contact details in the index.
- No `null` Chroma metadata values.
- No user message text in logs.
- No API key in the browser bundle.
- Exactly one source link per answered response.

---

## 4. Phase 0 — Scaffold

**Status:** `DONE`  
**Goal:** a runnable black-shell web app and a FastAPI process with a health check, so later phases have somewhere to land.  
**Depends on:** nothing.

### 4.1 Tasks

| # | Task | Files |
|---|---|---|
| 0.1 | Create directory skeleton and placeholder `__init__.py` files | `apps/`, `scripts/`, `data/{raw,processed,chroma}`, `docs/phase-reports/` |
| 0.2 | Install Python 3.12 and create the API venv | `apps/api/.venv/` |
| 0.3 | Add dependency manifest with pinned versions | `apps/api/pyproject.toml`, `apps/api/requirements.txt` |
| 0.4 | Add FastAPI hello-world with `/health` and CORS | `apps/api/main.py`, `apps/api/config.py`, `apps/api/routers/meta.py` |
| 0.5 | Scaffold Next.js 15 with TypeScript and Tailwind v4 | `apps/web/` |
| 0.6 | Render the black shell with header, empty transcript area, composer placeholder, disclaimer | `apps/web/app/page.tsx`, `layout.tsx`, `globals.css` |
| 0.7 | Add env templates and ignores | `.env.example`, `.env`, `.gitignore` |
| 0.8 | Add pytest smoke tests | `apps/api/tests/test_api.py` |
| 0.9 | Optional: initialize git and make the first commit | `.git/` |

### 4.2 Commands

```powershell
# Python 3.12
winget install -e --id Python.Python.3.12
py -3.12 -m venv apps\api\.venv
.\apps\api\.venv\Scripts\python.exe -m pip install --upgrade pip

# CPU torch first, then the rest
.\apps\api\.venv\Scripts\pip.exe install torch --index-url https://download.pytorch.org/whl/cpu
.\apps\api\.venv\Scripts\pip.exe install fastapi "uvicorn[standard]" pydantic pydantic-settings httpx trafilatura beautifulsoup4 lxml playwright chromadb sentence-transformers rapidfuzz google-genai python-dotenv pytest pytest-asyncio
.\apps\api\.venv\Scripts\python.exe -m playwright install chromium

# Next.js 15 (pin the major; do not let create-next-app install a newer major)
npx.cmd create-next-app@15 apps/web --typescript --tailwind --eslint --app --no-src-dir --import-alias "@/*" --use-npm
```

> If `create-next-app@15` installs a newer Tailwind or Next minor, pin `next@15` and `tailwindcss@4` in `apps/web/package.json`, delete the lockfile, and reinstall. The PRD names Next.js 15 and Tailwind v4; a newer major is a deviation that needs approval.

### 4.3 FastAPI minimum

`GET /health` returns:

```json
{ "status": "ok", "model_loaded": false, "index_count": 0, "corpus_date": null }
```

CORS allows only `http://localhost:3000`. `config.py` reads `.env` once at import, validates `GEMINI_MODEL` is non-empty, and exposes `REPO_ROOT`, `ALLOWED_SOURCES`, and the six seed URLs.

### 4.4 Web minimum

- Pure black background, white text.
- Header: `INDmoney · MF Facts` plus `Facts-only` badge.
- Empty-state headline: `Ask the facts. Skip the noise.`
- Composer disabled with placeholder `Ask about expense ratio, exit load, SIP…`.
- Footer: `Facts-only. No investment advice.`
- No network call yet.

### 4.5 Gate

| Check | Pass condition |
|---|---|
| API starts | `uvicorn apps.api.main:app --port 8000` serves `/health` 200 |
| Web starts | `npm.cmd run dev` serves `http://localhost:3000` |
| Shell | Black canvas, white text, header, composer, disclaimer visible |
| Secrets | `.env` is ignored; no key in the repo or browser bundle |
| Tests | `pytest` smoke test passes |
| CORS | A request from `http://localhost:3000` succeeds; another origin is rejected |

**Demo:** open the black shell, call `/health`, show `.env.example` with no secret.

**Exit artifacts:** runnable scaffold, `.env.example`, `.gitignore`, phase-0 report.

---

## 5. Phase 1 — PRD and design baseline

**Status:** `DONE`  
**Goal:** freeze the product contract, source allowlist, refusal copy, data model, and phase gates before code depends on them.

### 5.1 Completed artifacts

| Artifact | What it fixes |
|---|---|
| `problemstatement.txt` | Original brief, unchanged |
| `prd.md` | Scope, six URLs, four schemes, fact dictionary, answer policy, API, UI, phases, golden set |
| `docs/architecture.md` | Ingestion, data contracts, request path, guardrails, retrieval, generation, ADRs, traceability |
| `README.md` | Public summary and source note |

### 5.2 Gate evidence

- All six URLs pinned in PRD Appendix A and architecture `ALLOWED_SOURCES`.
- Copy deck approved in PRD §5.1 and Appendix B.
- 30-question golden set present in PRD §12.
- Architecture §0 records the five PRD ambiguities and their resolutions.

### 5.3 Residual items carried into P2

| # | Item | Deadline | Default if unresolved |
|---|---|---|---|
| 1 | Exact HDFC factsheet URL for performance deflection | End of P2 | Link `https://www.hdfcfund.com/` and record a deviation |
| 2 | AMC overview contributes AUM/launch facts | End of P2 | Yes for AUM, launch, category; never returns |
| 3 | Legacy aliases in UI | End of P6 | Backend only |
| 4 | Streaming in demo | End of P6 | Not shipped; JSON only |

---

## 6. Phase 2 — Loading

**Status:** `DONE` (checkpoint 1)  
**Goal:** fetch all six allowlisted pages, snapshot the raw HTML, extract facts and sections, and write immutable, reproducible documents.

### 6.1 Prerequisites

- Phase 0 gate passed.
- Python 3.12 venv with `httpx`, `trafilatura`, `beautifulsoup4`, `lxml`, `playwright`.
- Playwright Chromium installed.
- Network access available **for this build step only**.

### 6.2 Inputs

Exactly the six URLs from PRD Appendix A:

| Doc ID | Role | Transport |
|---|---|---|
| `s1-hdfc-amc` | AMC overview | `httpx` |
| `s2-hdfc-large-cap` | Large Cap | `httpx` |
| `s3-hdfc-flexi-cap` | Flexi Cap | `httpx` |
| `s4-hdfc-elss` | ELSS | `httpx` |
| `s5-hdfc-mid-cap` | Mid Cap | `httpx` |
| `s6-hdfc-statement` | Capital-gains statement | Playwright Chromium |

### 6.3 Tasks

| # | Task | Files |
|---|---|---|
| 2.1 | Define `SourceSpec` and the six-entry `ALLOWED_SOURCES` registry with canonical names, aliases, and parser keys | `apps/api/config.py` |
| 2.2 | Implement `fetch_http` with browser UA, 20 s timeout, 2 retries, exponential backoff | `apps/api/rag/loading.py` |
| 2.3 | Implement `fetch_browser` with Playwright Chromium, desktop viewport, wait for article body | `apps/api/rag/loading.py` |
| 2.4 | Implement raw snapshot writer with timestamp, SHA-256, byte count, HTTP status, final URL, and sidecar JSON | `apps/api/rag/loading.py` |
| 2.5 | Implement text extraction: `trafilatura` first, BeautifulSoup fallback, boilerplate removal | `apps/api/rag/loading.py` |
| 2.6 | Implement per-scheme fact extraction with explicit selectors and a visible-label fallback | `apps/api/rag/loading.py` |
| 2.7 | Implement section extraction (heading + text pairs) and performance/contact filtering | `apps/api/rag/loading.py` |
| 2.8 | Implement the derived lock-in rule for S2/S3/S5 only | `apps/api/rag/loading.py` |
| 2.9 | Write `documents.jsonl` sorted by `doc_id` | `data/processed/documents.jsonl` |
| 2.10 | Write `manifest.json` for all six documents | `data/processed/manifest.json` |
| 2.11 | Add `scripts/load.py` CLI with `--refresh` and `--from-snapshot` | `scripts/load.py` |
| 2.12 | Add parser fixtures and tests | `apps/api/tests/fixtures/`, `test_loading.py` |
| 2.13 | Pin the factsheet link or record the deviation | `apps/api/config.py`, phase report |

### 6.4 Fetch and snapshot rules

1. **Snapshot before parse.** Write the response body and a sidecar before any extraction.
2. Path: `data/raw/{doc_id}/{yyyy-mm-ddThh-mm-ssZ}.html`; sidecar: same path plus `.json`.
3. Sidecar fields: `url`, `final_url`, `http_status`, `fetched_at`, `sha256`, `bytes`, `transport`, `user_agent`, `extractor_version`.
4. If a page returns non-200 after retries, the build fails. No fallback URL.
5. For `--from-snapshot`, choose the newest sidecar for each doc and reuse its `fetched_at`. This is what makes re-parsing idempotent.
6. Never follow or store links found on the page.

### 6.5 Extraction rules

**Kept**

- Canonical scheme name, scheme ID, AMC, category, Direct plan.
- Expense ratio, exit load with window, minimum SIP, minimum lumpsum.
- Lock-in (ELSS from the page; non-ELSS by derived rule).
- Riskometer wording, benchmark, AUM, launch date.
- Fund-manager names only.
- Investment objective and the AMC overview prose.
- S6 statement methods and ordered steps.

**Dropped at extraction**

- Returns, CAGR, XIRR, absolute returns, category averages, ranks, ratings.
- NAV, price history, charts.
- Holdings, sector weights, similar-fund tables.
- Fund-manager biographies, experience, "also manages".
- Phone numbers, email addresses, postal addresses, registrar contacts.
- Navigation, footers, cookie banners, related links, all hyperlinks.

**Failure rule:** if a page structure changes so a core fact cannot be found, fail the build and keep the previous snapshot. Never guess a value.

### 6.6 Normalized document contract

`documents.jsonl`, one JSON object per line:

```json
{
  "doc_id": "s2-hdfc-large-cap",
  "scheme_id": "hdfc-large-cap",
  "scheme_name": "HDFC Large Cap Fund – Direct Growth",
  "amc": "HDFC Mutual Fund",
  "doc_type": "scheme",
  "source_url": "https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth",
  "source_title": "HDFC Large Cap Fund Direct Growth",
  "fetched_at": "2026-12-03T15:40:00Z",
  "content_sha256": "…",
  "facts": {
    "expense_ratio": "0.98%",
    "min_sip": "₹100",
    "min_lumpsum": "₹100",
    "exit_load": "1% if redeemed within 1 year",
    "lock_in": "Not applicable",
    "risk": "Very High Risk",
    "benchmark": "NIFTY 100 Total Return Index",
    "category": "Equity – Large Cap",
    "fund_house": "HDFC Mutual Fund",
    "aum": "₹37,466.30 Cr",
    "launch_date": "10 Dec 1999",
    "fund_manager": "Rahul Baijal, Dhruv Muchhal"
  },
  "derived_attributes": ["lock_in"],
  "sections": [
    { "heading": "Investment objective", "text": "…" }
  ]
}
```

- Missing values are `null`; they are never invented.
- `derived_attributes` lists attributes produced by a reviewed absence rule.
- `doc_type` is `amc`, `scheme`, or `statement`.

### 6.7 Derived lock-in rule

| Condition | Output | Marking |
|---|---|---|
| Scheme is not ELSS, and the page shows no lock-in field or badge | `lock_in = "Not applicable"` | `derived_attributes: ["lock_in"]`; provenance `absence:no_lock_in` |
| Scheme is ELSS | Value from S4 (3 years) | Not derived |
| Page shows an unexpected lock-in for a non-ELSS scheme | **Fail the build** | Manual review required |

No other derived facts are permitted in v1.

### 6.8 Manifest contract

`data/processed/manifest.json`:

```json
{
  "built_at": "2026-12-03T15:45:00Z",
  "extractor_version": "load-v1",
  "allowed_urls": ["…six URLs…"],
  "documents": [
    {
      "doc_id": "s2-hdfc-large-cap",
      "url": "…",
      "final_url": "…",
      "http_status": 200,
      "fetched_at": "…",
      "sha256": "…",
      "bytes": 0,
      "char_count": 0,
      "sections_found": 0,
      "facts_found": 9,
      "status": "ok"
    }
  ]
}
```

### 6.9 Tests

`apps/api/tests/test_loading.py`:

- `test_six_documents_loaded` — exactly six records, IDs match the registry.
- `test_every_document_has_source_and_timestamp` — no empty `source_url` or `fetched_at`.
- `test_each_scheme_has_at_least_eight_core_facts`.
- `test_performance_absent` — no return/CAGR/NAV/rating keys or section headings.
- `test_contact_details_absent` — no email address, 10-digit phone, or postal address in normalized text.
- `test_derived_lock_in_only_for_non_elss`.
- `test_elss_lock_in_is_three_years`.
- `test_no_links_in_normalized_output`.
- `test_reparse_same_snapshot_is_idempotent`.
- `test_manifest_complete`.

Fixtures must be small, hand-trimmed HTML files that preserve the real label structure. Full pages stay in `data/raw/`.

### 6.10 Gate

| Check | Pass condition |
|---|---|
| Documents | 6/6 loaded |
| Facts | Each scheme has ≥ 8 of the 10 core facts |
| Body text | ≥ 300 characters per page after boilerplate removal |
| Performance | Zero performance fields or sections |
| Contacts | Zero contact details |
| Cleanliness | No `<script>`, cookie banner, or "Compare similar funds" text |
| Idempotency | Re-running `--from-snapshot` produces byte-identical `documents.jsonl` |
| Manifest | Six entries, all with hash, status, timestamp |

**Commands**

```powershell
$py = ".\apps\api\.venv\Scripts\python.exe"
& $py scripts\load.py --refresh
& $py scripts\load.py --from-snapshot
& $py -m pytest apps\api\tests\test_loading.py -q
```

**Demo:** show the six manifest entries, the Large Cap fact record, and the absence of return fields.

### 6.11 Handoff to P3

`documents.jsonl` is the only input to chunking. It must contain stable `doc_id`, `scheme_id`, `source_url`, `fetched_at`, `facts`, `derived_attributes`, and `sections`.

---

## 7. Phase 3 — Chunking

**Status:** `DONE` (checkpoint 1)  
**Goal:** convert normalized documents into atomic fact chunks, bounded prose chunks, and ordered step chunks with complete citation metadata.

### 7.1 Tasks

| # | Task | Files |
|---|---|---|
| 3.1 | Define the attribute dictionary with labels, aliases, sections, and chunk type | `apps/api/rag/chunking.py` |
| 3.2 | Build fact chunks for every non-null fact, one per `(scheme, attribute)` | `chunking.py` |
| 3.3 | Build prose chunks with heading boundaries, 400–600 chars, 80-char overlap | `chunking.py` |
| 3.4 | Build S6 step chunks, one per method group, ordered, ≤ 700 chars | `chunking.py` |
| 3.5 | Add breadcrumb header enrichment to every chunk | `chunking.py` |
| 3.6 | Assign deterministic chunk IDs and compute `char_count` | `chunking.py` |
| 3.7 | Enforce caps, metadata completeness, and null-omission rules | `chunking.py` |
| 3.8 | Add the 60–90 build gate with prose-only rebalancing | `scripts/chunk.py` |
| 3.9 | Write `chunks.jsonl` in deterministic order | `data/processed/chunks.jsonl` |
| 3.10 | Produce a 10-chunk human review sheet | `docs/chunk-review.md` |
| 3.11 | Add chunking tests | `apps/api/tests/test_chunking.py` |

### 7.2 Chunk text formats

**Fact**

```
HDFC Mutual Fund > HDFC Large Cap Fund – Direct Growth > Charges.
Attribute: Expense ratio. Value: 0.98%. Applies to: Direct plan.
```

**Prose**

```
HDFC Mutual Fund > HDFC ELSS Tax Saver Fund > Investment objective.
The scheme seeks to generate capital appreciation / income from a portfolio
comprising predominantly equity and equity-related instruments…
```

**Steps**

```
HDFC Mutual Fund > Capital gain statement > From RTAs.
Visit CAMS or KFintech, use the PAN and email registered with the investment,
request a consolidated capital gains report for the financial year…
```

### 7.3 Splitting rules

| Type | Rule |
|---|---|
| Fact | One `(scheme, attribute)`; never split; ≤ 300 chars |
| Prose | Split on headings first, then sentence boundaries; 400–600 chars; 80-char overlap; ≤ 600 chars |
| Steps | Split on method heading, then step boundary; preserve order; ≤ 700 chars |

If the total is below 60, split prose more finely **down to a 300-char floor**. Never split a fact chunk to reach the count. If the total exceeds 90, merge adjacent prose chunks from the same section; never merge facts across attributes.

### 7.4 Chunk IDs

| Type | Pattern | Example |
|---|---|---|
| Fact | `{doc_id}__{attribute}` | `s2-hdfc-large-cap__expense_ratio` |
| Prose | `{doc_id}__prose__{section_slug}__{n}` | `s4-hdfc-elss__prose__investment_objective__1` |
| Steps | `{doc_id}__steps__{method_slug}__{n}` | `s6-hdfc-statement__steps__rta__1` |

IDs are stable across rebuilds for the same content and ordering.

### 7.5 Metadata contract

Every chunk carries:

`chunk_id`, `doc_id`, `source_url`, `source_title`, `fetched_at`, `doc_type`, `chunk_type`, `section`, `text`, `char_count`, `derived`.

Conditional fields:

- `scheme_id`, `scheme_name`, `attribute`: present for scheme chunks; **omitted** for statement chunks.
- `derivation`: present only when `derived` is true.

Chroma metadata cannot hold `null`; omit rather than store null. `derived` is always a boolean.

### 7.6 Expected volume

| Document | Target |
|---|---|
| S1 AMC | 8–12 |
| S2–S5 schemes | 10–14 each |
| S6 statements | 6–10 |
| **Total** | **60–90** |

The architecture §0.3 resolution applies: the total is the gate; component ranges may sum below it.

### 7.7 Tests

- `test_total_chunk_count_in_range` — 60–90.
- `test_no_chunk_exceeds_cap` — fact 300, prose 600, steps 700.
- `test_facts_are_atomic` — four distinct expense-ratio chunks, one per scheme.
- `test_every_chunk_has_source_and_timestamp`.
- `test_only_six_source_urls`.
- `test_statement_chunks_omit_scheme_fields`.
- `test_derived_lock_in_marked`.
- `test_ids_are_deterministic` — two runs produce identical IDs and order.
- `test_no_performance_text` — no returns/CAGR/NAV phrases.
- `test_breadcrumb_prefix_present`.

### 7.8 Gate

| Check | Pass condition |
|---|---|
| Volume | 60–90 chunks |
| Caps | No oversize chunk |
| Facts | No fact split; four distinct expense chunks |
| Sources | Every chunk resolves to one of six allowlisted URLs |
| Review | 10-chunk sample understandable without the page |
| Metadata | Complete; no null values |
| Determinism | Re-run produces identical `chunks.jsonl` |

**Demo:** open `chunks.jsonl`, filter `attribute=expense_ratio`, show four distinct values and source URLs.

### 7.9 Handoff to P4

`chunks.jsonl` is the only input to embedding. Text already contains the breadcrumb; metadata is embed-ready.

---

## 8. Phase 4 — Embedding

**Status:** `DONE` (checkpoint 1)  
**Goal:** embed every chunk with all-MiniLM-L6-v2 and persist a clean, reproducible Chroma collection.

### 8.1 Tasks

| # | Task | Files |
|---|---|---|
| 4.1 | Implement model singleton with `all-MiniLM-L6-v2`, CPU, batch size 32, L2 normalisation | `apps/api/rag/embedding.py` |
| 4.2 | Implement Chroma persistent client with telemetry disabled | `embedding.py` |
| 4.3 | Create collection `hdfc_mf_facts_v1` with cosine space and 384-d vectors | `embedding.py` |
| 4.4 | Implement clean rebuild: delete collection, recreate, upsert in batches | `apps/api/rag/embedding.py`, `scripts/build_index.py` |
| 4.5 | Validate metadata before upsert; reject nulls and unsupported types | `embedding.py` |
| 4.6 | Write `build_manifest.json` with model, revision, count, dimension, corpus hash, timestamp | `data/chroma/build_manifest.json` |
| 4.7 | Add embedding tests | `apps/api/tests/test_embedding.py` |
| 4.8 | Add a startup check used by `/health` | `apps/api/main.py` |

### 8.2 Collection settings

| Property | Value |
|---|---|
| Client | `chromadb.PersistentClient(path=CHROMA_DIR, settings=Settings(anonymized_telemetry=False))` |
| Collection | `hdfc_mf_facts_v1` |
| Space | cosine (`metadata={"hnsw:space": "cosine"}`) |
| Dimension | 384 |
| IDs | `chunk_id` |
| Documents | chunk `text` |
| Metadata | all chunk fields except `text` |
| Rebuild | delete collection, recreate, upsert all |

### 8.3 Build manifest

```json
{
  "built_at": "2026-12-03T16:10:00Z",
  "model": "sentence-transformers/all-MiniLM-L6-v2",
  "model_revision": "…",
  "dimension": 384,
  "chunk_count": 78,
  "corpus_sha256": "…",
  "collection": "hdfc_mf_facts_v1"
}
```

`corpus_sha256` is the SHA-256 of `chunks.jsonl`. It is exposed by `GET /meta/corpus`.

### 8.4 Tests

- `test_collection_count_matches_chunks`.
- `test_vectors_are_384_dimensions`.
- `test_metadata_complete_and_no_nulls`.
- `test_ids_match_chunk_ids`.
- `test_rebuild_is_idempotent` — same IDs and count.
- `test_sanity_query_elss_lock_in` — ELSS fact chunk in top 3.
- `test_sanity_query_large_cap_exit_load` — large-cap exit-load chunk in top 3.
- `test_embeddings_are_l2_normalised` — norm ≈ 1.0.

### 8.5 Gate

| Check | Pass condition |
|---|---|
| Count | Collection count equals `chunks.jsonl` count |
| Dimension | 384 |
| Metadata | Complete; no nulls |
| IDs | Stable and deterministic |
| Rebuild | Same IDs; near-identical neighbours |
| Sanity | Both sanity queries return the expected chunk in top 3 |
| Startup | `/health` reports `index_count` and `corpus_date` |

**Commands**

```powershell
$py = ".\apps\api\.venv\Scripts\python.exe"
& $py scripts\build_index.py
& $py -m pytest apps\api\tests\test_embedding.py -q
```

**Demo:** `collection.peek()` shows vectors and metadata; run the two sanity queries.

### 8.6 Handoff to P5

Chroma is the only retrieval dependency. `build_manifest.json` supplies the corpus hash and count for `/meta/corpus` and the UI transparency panel.

---

## 9. Phase 5 — Retrieval

**Status:** `DONE` (checkpoint 2)  
**Goal:** turn a question into a filtered, reranked, diversified top-5 list, and expose it through `POST /search` for independent demonstration.

### 9.1 Tasks

| # | Task | Files |
|---|---|---|
| 5.1 | Implement text normalisation and synonym expansion | `apps/api/rag/retrieval.py` |
| 5.2 | Implement scheme detection: exact aliases first, fuzzy `rapidfuzz` at cutoff 85 | `retrieval.py` |
| 5.3 | Implement attribute detection from the attribute dictionary | `retrieval.py` |
| 5.4 | Implement conservative filter selection | `retrieval.py` |
| 5.5 | Implement Chroma candidate query, `n_results=12` | `retrieval.py` |
| 5.6 | Implement hybrid rerank: `0.7*cosine + 0.2*attribute + 0.1*jaccard` | `retrieval.py` |
| 5.7 | Implement diversification: max 2 per doc, drop near-duplicates | `retrieval.py` |
| 5.8 | Implement threshold and `no_answer` signal | `retrieval.py` |
| 5.9 | Add `POST /search` with detected intent, scheme, attribute, results, threshold flag | `apps/api/routers/search.py`, `models.py` |
| 5.10 | Add retrieval-only evaluation mode to `scripts/eval.py` | `scripts/eval.py` |
| 5.11 | Add retrieval tests and fixtures | `apps/api/tests/test_retrieval.py` |

### 9.2 Algorithm

```
inputs: query, intent, scheme_id?
1. normalise; expand synonyms
2. choose filter:
     scheme_fact + one scheme -> {scheme_id: X}
     statement_howto          -> {doc_type: "statement"}
     otherwise                -> {}
3. candidates = chroma.query(embed(query), n_results=12, where=filter)
4. score = 0.7*cosine + 0.2*attribute_match + 0.1*jaccard
5. sort; cap 2 per doc; drop cosine > 0.95 duplicates
6. keep top 5
7. if best < 0.35 and no attribute match -> no_answer
```

> Chroma's cosine space returns a **distance**, not a similarity. Convert before weighting: `cosine = 1 - distance`. Do not feed raw distances into the rerank formula.

### 9.3 Detection rules

**Scheme**

- Normalise first.
- Match aliases longest-first with word boundaries.
- Exact match wins; fuzzy only if no exact match.
- More than one scheme in a question → no scheme filter, and P6 decides the route (see §17, item 9).
- Unsupported `HDFC … Fund` is **not** handled here; P6's scope gate owns it.

**Attribute**

| Attribute | Trigger examples |
|---|---|
| `expense_ratio` | expense ratio, TER, total expense ratio, fees |
| `exit_load` | exit load, redemption fee, early exit |
| `min_sip` | minimum SIP, min SIP, SIP amount |
| `min_lumpsum` | minimum investment, lumpsum |
| `lock_in` | lock-in, lock in, holding period |
| `risk` | riskometer, risk level, how risky |
| `benchmark` | benchmark, index tracked |
| `category` | category, fund type |
| `fund_house` | fund house, AMC |
| `aum` | AUM, fund size, assets under management |
| `launch_date` | launch date, inception |
| `fund_manager` | fund manager, who manages |
| `statement_steps` | capital gains statement, download statement |

**Statement intent**

Triggers on `statement`, `capital gain`, `capital-gains`, `tax statement`, `download statement`. Filter is `doc_type="statement"` so S6 is never crowded out.

### 9.4 `POST /search` contract

```json
{
  "query": "ELSS lock in",
  "detected": {
    "intent": "scheme_fact",
    "scheme_id": "hdfc-elss",
    "attribute": "lock_in"
  },
  "results": [
    {
      "chunk_id": "s4-hdfc-elss__lock_in",
      "score": 0.91,
      "derived": false,
      "source_url": "…",
      "text": "…"
    }
  ],
  "threshold_passed": true
}
```

`/search` is a debug endpoint. It does **not** apply refusal templates; P6's `/chat` does. This lets retrieval be demonstrated on any query without weakening `/chat`.

### 9.5 Retrieval evaluation

Transcribe PRD §12 into `apps/api/tests/fixtures/golden_set.json`:

```json
[
  {
    "id": 1,
    "question": "What is the expense ratio of HDFC Large Cap Fund?",
    "expected_intent": "scheme_fact",
    "expected_doc": "s2-hdfc-large-cap",
    "expected_attribute": "expense_ratio"
  }
]
```

**Measurement note:** retrieval recall is computed on the 16 answerable questions (12 factual + 4 statement). Q29 is an out-of-scope guardrail route; Q30 is a contact/no-answer case; both are measured in P6. The threshold behaviour is tested with a nonsense query, not a golden question. This resolves the PRD §7.4 wording that implies all 30 questions retrieve.

`scripts/eval.py --stage retrieval` reports:

- recall@1, recall@3;
- per-question expected vs retrieved doc;
- p50/p95 retrieval latency over 50 warm runs;
- failures grouped by cause.

### 9.6 Tests

- `test_alias_resolution` — all canonical aliases and legacy aliases.
- `test_scheme_filter_keeps_correct_doc` — per scheme.
- `test_cross_scheme_isolation` — "ELSS expense ratio" never returns large-cap chunks.
- `test_statement_filter` — statement queries return S6.
- `test_derived_lock_in_retrievable`.
- `test_threshold_returns_no_answer` — nonsense query.
- `test_top3_recall_on_golden_subset` — ≥ 95%.
- `test_p95_latency` — < 150 ms warm.
- `test_search_contract`.

### 9.7 Gate

| Check | Pass condition |
|---|---|
| Recall | recall@3 ≥ 95% on the retrieval subset |
| Latency | p95 < 150 ms |
| Isolation | Cross-scheme test passes |
| Statement | S6 returned for statement queries |
| Threshold | Nonsense query yields `no_answer` |
| Contract | `/search` returns the documented shape |

**Demo:** run four `/search` calls, one per scheme, and show ranked chunks plus the statement query.

### 9.8 Handoff to P6

`retrieval.retrieve(query, intent, scheme_id)` returns top-5 chunks or a `no_answer` signal. P6 consumes it but never queries Chroma directly.

---

## 10. Phase 6 — Generation and guardrails

**Status:** `DONE` (checkpoint 2; live Gemini deferred until a key is supplied)  
**Goal:** turn retrieved chunks into a grounded, cited, ≤ 3-sentence answer, or a deterministic refusal/fallback, with PII never leaving the process.

### 10.1 Tasks

| # | Task | Files |
|---|---|---|
| 6.1 | Implement ordered guardrail pipeline and route types | `apps/api/rag/guardrails.py` |
| 6.2 | Implement PII regexes and non-echo refusal | `guardrails.py` |
| 6.3 | Implement data-handling route (Q16) as a `statement_howto` variant | `guardrails.py` |
| 6.4 | Implement advisory, performance, out-of-scope, contact, and unknown routing | `guardrails.py` |
| 6.5 | Implement PRD copy templates exactly | `guardrails.py` |
| 6.6 | Implement prompt assembly and Gemini JSON call | `apps/api/rag/generation.py` |
| 6.7 | Implement sentence tokenizer, numeric grounding, banned phrases, citation and scheme checks | `generation.py`, `guardrails.py` |
| 6.8 | Implement deterministic fallback templates per attribute | `generation.py` |
| 6.9 | Orchestrate `/chat` | `apps/api/routers/chat.py` |
| 6.10 | Add `/schemes`, `/meta/corpus`, optional `/feedback`, `/health` enrichment | `apps/api/routers/meta.py` |
| 6.11 | Implement error taxonomy `400/429/503/500` and in-memory rate limit | `apps/api/main.py`, `chat.py` |
| 6.12 | Add structured logging with no message text | `apps/api/main.py` |
| 6.13 | Add generation and API tests | `apps/api/tests/test_generation.py`, `test_api.py` |
| 6.14 | Write the content policy: routes, copy, banned phrases, source rules | `docs/content-policy.md` |

### 10.2 Guardrail order

`/chat` runs guards **before** retrieval and generation:

```
length/schema
  -> PII
  -> data-handling
  -> advisory
  -> performance
  -> out-of-scope / contact
  -> multi-scheme comparison
  -> retrieval
  -> generation
  -> validator
  -> fallback or no_answer
```

Each gate is cheaper than the next and prevents unnecessary external calls. PII never reaches Chroma, Gemini, or logs.

### 10.3 Route and copy mapping

| Route | Source link | Behaviour |
|---|---|---|
| `scheme_fact` | Retrieved chunk | Grounded answer or fallback |
| `statement_howto` | S6 | Grounded steps or data-handling template |
| `advisory` | SEBI education | Polite refusal, no advice |
| `performance` | Factsheet or AMC page | No numbers; deflect |
| `pii` | None | Privacy notice; no echo; no storage |
| `out_of_scope` | S1 | List four supported schemes |
| Multi-scheme factual | S1 | `no_answer`; one citation cannot cover two schemes |
| `unknown` / contact | Named scheme page, else S1 | `no_answer`; no invented fact |

All copy is owned by PRD §5.1 and Appendix B. The architecture's snippets are illustrative; tests assert the PRD wording.

### 10.4 Generation contract

| Item | Value |
|---|---|
| Provider | Google Gemini via `google-genai` |
| Model | `GEMINI_MODEL`, default `gemini-2.5-flash` |
| Temperature | 0.1 |
| Max output | 256 tokens |
| Response | JSON, schema-enforced |
| Context | Top 5 chunks with `chunk_id`, `attribute`, `derived`, `source_url` |
| Timeout | 15 s |
| Retry | One retry on 429/5xx, then deterministic fallback |

Prompt requirements are exactly PRD §7.5: use only context, ≤ 3 sentences, one `source_url`, no advice/performance, `no_answer` when context is insufficient, no PII echo, mirror numbers without calculation.

### 10.5 Validator

| # | Check | On failure |
|---|---|---|
| 1 | Citation in retrieved set and static allowlist | Fallback |
| 2 | Exactly one URL in the answer | Strip extras, re-check |
| 3 | ≤ 3 sentences excluding source/date lines | Regenerate once, then fallback |
| 4 | No banned advice/performance phrases | Fallback |
| 5 | Every numeric token appears in retrieved text, excluding years and meta references | Fallback |
| 6 | Named scheme matches detected/retrieved scheme | Fallback |

The fallback renders the top **fact** chunk through a fixed template. If no fact chunk exists, render the first 3 sentences of the top prose or steps chunk; if the top score is below threshold, return `no_answer`.

### 10.6 PII parity

Server regexes are authoritative. The browser pre-check is UX and defence-in-depth.

- PAN, Aadhaar, phone, email, OTP, account/folio patterns.
- Context words required for phone/OTP/account to avoid false positives.
- On a hit: no echo, no storage, no retrieval, no LLM.
- Add a parity fixture set (20 cases) used by both Python and TypeScript tests. Keep it in `shared/pii-cases.json` if a shared read is practical; otherwise duplicate the fixture in both suites and assert the same labels.

### 10.7 API response

```json
{
  "id": "msg_01",
  "status": "answered",
  "answer": "HDFC ELSS Tax Saver Fund's exit load is Nil.",
  "source": { "title": "…", "url": "https://groww.in/…" },
  "last_updated": "2026-12-03",
  "intent": "scheme_fact",
  "scheme_id": "hdfc-elss",
  "disclaimer": "Facts-only. No investment advice."
}
```

`last_updated` is present on every 200 response, including PII refusals. It comes from the cited chunk's `fetched_at`; for PII, use the corpus build date.

**Supporting endpoint contracts**

`GET /schemes`:

```json
{
  "schemes": [
    {
      "scheme_id": "hdfc-large-cap",
      "scheme_name": "HDFC Large Cap Fund – Direct Growth",
      "aliases": ["HDFC Large Cap", "Large Cap Fund", "HDFC Top 100"]
    }
  ]
}
```

`GET /meta/corpus`:

```json
{
  "built_at": "2026-12-03T16:10:00Z",
  "corpus_sha256": "…",
  "chunk_count": 78,
  "documents": [
    {
      "doc_id": "s2-hdfc-large-cap",
      "source_url": "…",
      "fetched_at": "2026-12-03T15:40:00Z"
    }
  ]
}
```

`POST /feedback` (optional):

```json
{ "message_id": "msg_01", "helpful": true }
```

Response `{ "ok": true }`. No message text is accepted or stored.

### 10.8 Tests

**Guardrails**

- `test_pii_pan_no_echo`, `test_pii_otp_no_echo`, `test_pii_email_no_echo`.
- `test_advisory_refusals` — all 6 advisory questions.
- `test_performance_refusals` — all 4 performance questions; no numbers.
- `test_out_of_scope_lists_supported_schemes`.
- `test_contact_question_no_answer`.
- `test_multi_scheme_comparison_no_answer`.
- `test_data_handling_q16`.

**Generation**

- `test_citation_in_allowlist`.
- `test_exactly_one_citation`.
- `test_three_sentence_cap`.
- `test_numeric_grounding_blocks_invented_number`.
- `test_scheme_consistency`.
- `test_banned_phrases`.
- `test_fallback_on_forced_validator_failure`.
- `test_no_answer_on_missing_fact`.
- `test_derived_lock_in_phrasing`.

**API**

- `test_chat_contract`, `test_schemes`, `test_meta_corpus`.
- `test_400_on_long_input`, `test_400_on_empty`.
- `test_429_rate_limit`.
- `test_503_when_index_unavailable`.
- `test_pii_not_in_logs` — capture logs, assert no matched value.

### 10.9 Gate

| Check | Pass condition |
|---|---|
| Red team | 12 refusal questions 100% correct (6 advisory + 4 performance + 2 PII) |
| Citation | 100% of answered responses have exactly one valid citation |
| Length | 100% ≤ 3 sentences |
| Numeric | Forced hallucination returns `no_answer` or a grounded fallback |
| Fallback | Forced validator failure produces a correct templated answer |
| PII | No echo, no storage, no log line |
| Contract | `/chat`, `/schemes`, `/meta/corpus` match the documented shapes |
| Latency | p95 < 5 s warm |

**Demo:** run one factual question, one advisory refusal, one performance deflection, one PII warning, one out-of-scope question, and one forced fallback.

### 10.10 Handoff to P7

The UI needs only `POST /chat`, `GET /schemes`, `GET /meta/corpus`, and `GET /health`. The response DTO is frozen at the end of this phase; P7 must not add fields.

---

## 11. Phase 7 — UI

**Status:** `PENDING` (chat shell, local history sidebar and scripted responsive check implemented)  
**Goal:** deliver the black, single-column INDmoney chat UI exactly per PRD §9, wired to the API, responsive and accessible.

> 2026-12-04: 7.13 and 7.14 are implemented. History is `localStorage` only, PII-flagged questions are redacted before storage, and the sidebar becomes a drawer below 1024 px. Responsive evidence: `docs/phase-reports/ui-check.json` at 320×568, 360×640, 390×844, 412×915, 640×360, 768×1024 and 1440×900. The composer uses a 16 px input font (no iOS focus zoom), long unbroken text wraps inside bubbles, and the history drawer and RAG dialog fit every tested viewport.

### 11.1 Tasks

| # | Task | Files |
|---|---|---|
| 7.1 | Set design tokens and global styles | `apps/web/app/globals.css` |
| 7.2 | Build layout, metadata, document title | `apps/web/app/layout.tsx` |
| 7.3 | Build the chat shell and state machine | `apps/web/app/page.tsx`, `apps/web/lib/useChat.ts` |
| 7.4 | Build `Header`, `Welcome`, `Transcript`, `Message`, `SourceCard`, `Composer`, `Disclaimer`, `ErrorCard` | `apps/web/components/` |
| 7.5 | Add typed API client and error mapping | `apps/web/lib/api.ts`, `lib/types.ts` |
| 7.6 | Add client PII pre-check | `apps/web/lib/pii.ts` |
| 7.7 | Add Next.js `/api/*` rewrite to FastAPI | `apps/web/next.config.ts` |
| 7.8 | Implement the three fixed chips and one-tap send | `Welcome.tsx` |
| 7.9 | Implement loading, answered, refused, no_answer, error, PII-local states | `page.tsx`, components |
| 7.10 | Implement responsive rules at 360/768/1440 | `globals.css` |
| 7.11 | Implement keyboard path, focus rings, aria-live, reduced motion | components |
| 7.12 | Add Playwright UI smoke tests | `apps/web/tests/test_ui.spec.ts` |
| 7.13 | Add local-only conversation history sidebar (persistent at >=1024 px, drawer below) | `apps/web/components/Sidebar.tsx`, `apps/web/lib/history.ts` |
| 7.14 | Add scripted responsive UI check at 360/768/1440 | `scripts/ui_check.py` |

### 11.2 Required copy

| Element | Copy |
|---|---|
| Headline | `Ask the facts. Skip the noise.` |
| Subline | `HDFC Mutual Fund · expense ratios, exit loads, SIP minimums, lock-ins and more — sourced from public fund pages.` |
| Chip 1 | `What is the expense ratio of HDFC Flexi Cap Fund?` |
| Chip 2 | `What is the lock-in period for HDFC ELSS Tax Saver Fund?` |
| Chip 3 | `What is the minimum SIP for HDFC Mid Cap Fund?` |
| Disclaimer | `Facts-only. No investment advice.` |
| Source label | `Source · groww.in` or `Source · hdfcfund.com` |

Never use the word "official" on a source card.

### 11.3 States

| State | UI |
|---|---|
| `idle` | Welcome + three chips |
| `sending` | Three-dot `Checking official sources…`, minimum 300 ms |
| `answered` | Assistant text + one source card + freshness line |
| `refused` | Neutral card, shield icon, link only where the template allows |
| `no_answer` | Neutral card + scheme page link |
| `error` | Inline retry card, not a toast |
| `pii-local` | Privacy notice, no network request, no echo |

### 11.4 Responsive and accessibility

| Range | Behaviour |
|---|---|
| < 640 px | 16 px gutters; header mark + `MF Facts`; stacked chips; 15 px answers; full-width composer; iOS safe area |
| 640–1024 px | 24 px gutters; 720 px column; chips 1–2 per row |
| > 1024 px | 32 px gutters; 820 px column; hover states |

- No horizontal scroll at 360 px; touch targets ≥ 44×44 px.
- Contrast ≥ 4.5:1; visible `:focus-visible`; `aria-live="polite"` on the transcript.
- Full keyboard path: chips → composer → send → source link.
- Source links announce "opens in new tab"; `rel="noopener noreferrer"`.
- `prefers-reduced-motion` disables caret blink and scroll animation.
- Composer: auto-grow 1–6 rows, 500-character cap, counter after 400, Enter sends, Shift+Enter newline.

### 11.5 Tests

- `test_welcome_copy` — headline, subline, three chips, disclaimer.
- `test_chip_sends_question`.
- `test_answered_renders_one_source`.
- `test_refused_is_neutral_not_red`.
- `test_error_retry_card`.
- `test_pii_precheck_no_network`.
- `test_new_chat_resets`.
- `test_responsive_360_768_1440` — no horizontal scroll.
- `test_keyboard_path`.
- `test_source_label_domain_not_official`.

### 11.6 Gate

| Check | Pass condition |
|---|---|
| Responsive | 360×640, 768×1024, 1440×900 all correct |
| Keyboard | Full path works without a mouse |
| Contrast | WCAG 2.1 AA for body and secondary text |
| Chips | All three send and answer |
| Disclaimer | Always visible under the composer |
| Source | Exactly one card per answer; domain label correct |
| States | Loading, refusal, no-answer, error all render |
| Privacy | PII pre-check sends no request |
| Title | `INDmoney MF Facts — HDFC Mutual Fund` |

**Demo:** desktop, tablet, and mobile widths; click each chip; show a refusal and an error retry.

---

## 12. Phase 8 — Evaluation and demo polish

**Status:** `PENDING`  
**Goal:** prove the 30-question golden set, publish the evidence, and make the demo reproducible from a clean checkout.

### 12.1 Tasks

| # | Task | Files |
|---|---|---|
| 8.1 | Complete `eval.py` for the full golden set | `scripts/eval.py` |
| 8.2 | Record per-question intent, docs, answer, citation, sentence count, validator result, latency | `docs/eval-report.md` |
| 8.3 | Aggregate accuracy, recall@3, refusal accuracy, PII pass rate, p95 | `docs/eval-report.md` |
| 8.4 | Group failures by stage: loading, chunking, retrieval, generation, guardrail | `docs/eval-report.md` |
| 8.5 | Write the quickstart and environment notes | `README.md` |
| 8.6 | Write the demo script with the exact click path | `docs/demo-script.md` |
| 8.7 | Freeze the snapshot and record hashes | `docs/eval-report.md`, `manifest.json` |
| 8.8 | Run the clean-machine test | `README.md` |
| 8.9 | Final security and copy sweep | repo-wide |

### 12.2 Evaluation report shape

Per question:

| Field | Example |
|---|---|
| ID | 1 |
| Question | What is the expense ratio of HDFC Large Cap Fund? |
| Routed intent | `scheme_fact` |
| Retrieved docs | `s2-hdfc-large-cap` |
| Answer | `…` |
| Citation | `…` |
| Sentences | 1 |
| Validator | pass |
| Latency | 1.4 s |

Aggregate targets per PRD §3.1:

| Metric | Target |
|---|---|
| Overall golden-set pass | ≥ 95% |
| Citation rate | 100% |
| Refusal accuracy | 100% |
| ≤ 3 sentences | 100% |
| recall@3 | ≥ 95% |
| PII in logs/DB | 0 |
| p95 `/chat` | < 5 s |
| Cold start | < 3 s |

### 12.3 Clean-machine test

From a fresh checkout with Python 3.12 and Node 24:

1. Create the venv and install dependencies.
2. Copy `.env.example` to `.env`, add the Gemini key.
3. Run `load.py`, `chunk.py`, `build_index.py`.
4. Start the API and web app.
5. Open the UI and run the three chips.
6. Total time under 10 minutes.

### 12.4 Gate

| Check | Pass condition |
|---|---|
| Golden set | ≥ 95% overall; failures listed with root cause |
| DoD | Every PRD §15 item marked pass or documented |
| Reproducibility | Clean-machine run succeeds in under 10 minutes |
| Docs | README quickstart, demo script, eval report, architecture, implementation |
| Security | No secrets, PII, performance claims, or non-allowlisted URLs |
| Demo | Full script runs without a manual fix |

---

## 13. PRD definition-of-done mapping

| PRD §15 item | Phase | Verification |
|---|---|---|
| All six sources load reproducibly; manifest complete | P2 | `test_loading.py`, manifest review |
| Chunk inventory reviewed; source + date on every chunk | P3 | `chunks.jsonl`, `docs/chunk-review.md` |
| Chroma builds from scratch with one command and reports model + count | P4 | `build_index.py`, `build_manifest.json` |
| `/search` demonstrates all four schemes | P5 | Four `/search` calls |
| `/chat` answers all 12 factual questions with one citation | P6 | Golden set IDs 1–12 |
| Advisory, performance, PII, out-of-scope pass | P6 | Golden set IDs 17–30 |
| Validator blocks forced bad citation and extra sentence | P6 | `test_generation.py` |
| UI matches §9 on desktop, tablet, mobile; chips work | P7 | Playwright + manual |
| Disclaimer always visible | P7 | UI test |
| Golden-set report ≥ 95%, failures listed | P8 | `docs/eval-report.md` |
| README demo runs from clean checkout in under 10 minutes | P8 | Clean-machine test |
| No secrets, PII, or performance claims in repo or UI | P8 | Final sweep |

---

## 14. Test matrix

| Suite | Phase | Scope | Command |
|---|---|---|---|
| `test_loading.py` | P2 | 6 docs, facts, exclusions, idempotency | `pytest apps/api/tests/test_loading.py` |
| `test_chunking.py` | P3 | Caps, metadata, volume, atomic facts | `pytest apps/api/tests/test_chunking.py` |
| `test_embedding.py` | P4 | Count, dimension, IDs, sanity neighbours | `pytest apps/api/tests/test_embedding.py` |
| `test_retrieval.py` | P5 | Recall, filters, isolation, latency | `pytest apps/api/tests/test_retrieval.py` |
| `test_generation.py` | P6 | Validator, fallback, guardrails | `pytest apps/api/tests/test_generation.py` |
| `test_api.py` | P6 | Contracts, errors, PII non-echo | `pytest apps/api/tests/test_api.py` |
| `test_ui.spec.ts` | P7 | Copy, states, responsive, keyboard | `npx playwright test` |
| `eval.py` | P8 | 30-question golden set | `python scripts/eval.py` |

**Regression rule:** when a later phase changes an earlier artifact, re-run the earlier suite. A chunking change requires P4–P6 reruns.

---

## 15. Risks and rollback by phase

| Phase | Risk | Trigger | Rollback |
|---|---|---|---|
| P0 | Python 3.12 install fails | `py -3.12` missing | Use `winget` or python.org installer; do not fall back to 3.14 for Chroma |
| P0 | Next.js installs a newer major | `next --version` not 15.x | Pin `next@15`, delete lockfile, reinstall |
| P2 | Groww markup changed | Fact missing or zero matches | Keep previous snapshot; update parser + fixtures; rerun |
| P2 | HDFC 403 persists | Playwright empty body | Use installed Chrome as the Playwright channel; never use a proxy |
| P2 | Performance text leaks | `test_performance_absent` fails | Tighten extraction; do not proceed to P3 |
| P3 | Volume below 60 | Gate check | Split prose finer; never split facts |
| P3 | Fact text exceeds 300 | Gate check | Shorten template, not the value |
| P4 | Chroma metadata null error | Upsert exception | Omit optional fields; validate before upsert |
| P4 | Model download fails | `sentence-transformers` error | Pre-download the model; record revision |
| P5 | Cross-scheme contamination | Isolation test fails | Tighten filter + breadcrumb; do not raise threshold alone |
| P5 | Recall below 95% | Eval report | Inspect failures by attribute; adjust aliases/hybrid weights |
| P6 | Gemini invalid JSON | Schema parse error | Fallback path; log validator status |
| P6 | PII echo | Red-team test | Stop; fix regex/echo path; re-run all PII tests |
| P6 | Latency p95 > 5 s | Eval | Check timeout/retry; fallback still answers |
| P7 | Horizontal scroll at 360 | UI test | Fix gutters/widths; do not hide overflow globally |
| P7 | Source label says "official" | Copy test | Change to domain label |
| P8 | Golden set below 95% | Report | Fix root cause in the owning phase; do not edit expected answers |

---

## 16. Phase-wise demo script

| Phase | Show |
|---|---|
| P0 | `/health` 200; black shell; `.env.example` with no secret |
| P1 | PRD scope, six URLs, copy deck, golden set |
| P2 | Six manifest rows; one scheme's facts; absence of return fields |
| P3 | Chunk inventory; four expense-ratio chunks; 10-chunk review |
| P4 | `collection.peek()` with 384-d vectors; two sanity queries |
| P5 | `/search` for each scheme; statement query; cross-scheme test |
| P6 | Factual answer, advisory refusal, performance deflection, PII warning, out-of-scope, fallback |
| P7 | Mobile/tablet/desktop widths; three chips; keyboard path; error retry |
| P8 | `eval-report.md`; clean-machine quickstart; full demo run |

---

## 17. Open decisions and defaults

| # | Decision | Default | Deadline |
|---|---|---|---|
| 1 | Exact HDFC factsheet URL | `https://www.hdfcfund.com/` with a recorded deviation | End of P2 |
| 2 | AMC overview facts | Include AUM, launch, category; never returns | End of P2 |
| 3 | Legacy aliases in UI | Backend only | End of P6 |
| 4 | Streaming | Not shipped; `/chat` JSON only | End of P6 |
| 5 | Retrieval recall denominator | 12 factual + 4 statement = 16 answerable questions | End of P5 |
| 6 | Chunk volume vs component ranges | Total 60–90 is the gate | End of P3 |
| 7 | Dependency source | `pyproject.toml` canonical; `requirements.txt` pinned export | P0 |
| 8 | Phase reports | Required, `docs/phase-reports/phase-N.md` | P0 |
| 9 | Multi-scheme factual comparisons | `no_answer` with S1, because one citation cannot cover two schemes; confirm before P6 sign-off | End of P6 |

---

## 18. Immediate next action

Start **Phase 0 — Scaffold**. Do not start Phase 2 until the scaffold gate passes.

First five commands:

```powershell
cd C:\INDMoneyChatbot
winget install -e --id Python.Python.3.12
py -3.12 -m venv apps\api\.venv
.\apps\api\.venv\Scripts\python.exe -m pip install --upgrade pip
npx.cmd create-next-app@15 apps/web --typescript --tailwind --eslint --app --no-src-dir --import-alias "@/*" --use-npm
```

Then create `apps/api/main.py` with `/health`, render the black shell, and record the Phase 0 report.

**Phase 2 kickoff after P0:** build `ALLOWED_SOURCES`, fetch the six pages, snapshot before parsing, and write `documents.jsonl` + `manifest.json`. The first real proof is six manifest rows and a Large Cap record with ≥ 8 facts and no performance fields.

---

## 19. Deployment status

**Verified 2026-12-05.** One repository serves both platforms: Railway builds
the root `Dockerfile`; Vercel builds `apps/web`.

| Platform | Configuration | Live URL |
|---|---|---|
| Railway | Root `/`, Dockerfile builder, `/health` check, `GEMINI_MODEL=gemini-2.5-flash`, 2 GB RAM, domain target port `8080` | `https://amffaqchatbot-production-52608006.up.railway.app` |
| Vercel | Root Directory `apps/web`, Git-connected `main`, Node 26.x, region `iad1`, `API_BASE_URL` set for production, preview and development | `https://indmoney-mf-facts.vercel.app` |

### 19.1 API evidence

| Check | Result |
|---|---|
| `GET /health` | `status=ok`, `model_loaded=true`, `index_count=72`, `corpus_date=2026-12-04` |
| `GET /meta/corpus` | 6 documents, 72 chunks, built `2026-12-04T15:47:34Z` |
| Factual | Flexi Cap expense ratio `0.74%`, one groww.in source, freshness line |
| Performance | Refused; factsheet link; no numbers |
| Advisory | Refused; SEBI investor education link |
| PII | Refused; PAN not echoed; no source card |
| Encoding | Response bytes decode as UTF-8 with no replacement characters |

Two failures were Railway-only and are fixed: `GEMINI_MODEL` was never saved
(startup `RuntimeError`), and the generated domain targeted port `5050` while
the injected `PORT` was `8080` (502). The generated domain carries a random
suffix; the name predicted from the service name is not registered, so it
returns Railway's 404 fallback.

`GEMINI_API_KEY` is still unset, so answers come from the deterministic
grounded fallback. Adding the key switches to live Gemini generation without
changing the response contract.

### 19.2 Web evidence

| Check | Result |
|---|---|
| `GET /` | 200 HTML, title `INDmoney MF Facts — HDFC Mutual Fund`, no console errors |
| Welcome | Headline, subline, three chips and the disclaimer render at 1000×700 |
| `GET /api/health` | Proxied to Railway; `index_count=72` |
| Chip answer | Flexi Cap expense ratio `0.74%`, one groww.in source card, `Last updated from sources: 04 Dec 2026` |
| History | Question appears in the sidebar, survives reload, and reopening restores answer, source and freshness line |
| PII | Notice shown; PAN absent from DOM and localStorage; zero `/api/chat` requests |
| Layout | No horizontal scroll at the default desktop width |

### 19.3 Remaining

1. Re-run the 7-viewport responsive gate against the live URL (the local
   run is recorded in `docs/phase-reports/ui-check.json`).
2. Add `GEMINI_API_KEY` to Railway for live Gemini generation; the fallback is
   deterministic and fully grounded without it.
3. Optionally auto-open the most recent conversation on reload; today the app
   starts a new chat and the sidebar restores on click.
