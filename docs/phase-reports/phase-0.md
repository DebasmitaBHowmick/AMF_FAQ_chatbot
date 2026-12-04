# Phase 0 — Scaffold

- **Status:** PASS
- **Date:** 2026-12-04
- **Environment:** Windows 10 Pro Education 10.0.19041 · Python 3.12.10 (`apps/api/.venv`) · Node 24.14.0 · npm 11.9.0 · Next.js 15.5.29 · Tailwind 4.3.5 · FastAPI 0.165.1 · pytest 9.2.0

## Commands run

```powershell
# Python 3.12.10 + venv (winget unavailable; see deviations)
<python-3.12>\python.exe -m venv apps\api\.venv
.\apps\api\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel

# CPU torch first, then the application stack
.\apps\api\.venv\Scripts\pip.exe install torch --index-url https://download.pytorch.org/whl/cpu
.\apps\api\.venv\Scripts\pip.exe install fastapi "uvicorn[standard]" pydantic pydantic-settings `
  httpx trafilatura beautifulsoup4 lxml playwright chromadb sentence-transformers `
  rapidfuzz google-genai python-dotenv pytest pytest-asyncio
.\apps\api\.venv\Scripts\python.exe -m playwright install chromium

# Web
npx.cmd -y create-next-app@15.3.3 apps/web --typescript --tailwind --eslint --app `
  --no-src-dir --import-alias "@/*" --use-npm --disable-git --turbopack
cd apps\web
npm.cmd install next@15.5.29 eslint-config-next@15.5.29
npm.cmd run build

# Gate
.\apps\api\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --port 8000
npm.cmd run dev
.\apps\api\.venv\Scripts\python.exe -m pytest
```

## Task checklist

| # | Task | Result |
|---|---|---|
| 0.1 | Directory skeleton and `__init__.py` placeholders | Done — `apps/api/{rag,routers,tests}`, `apps/web`, `scripts`, `data/{raw,processed,chroma}`, `docs/phase-reports`, `shared` |
| 0.2 | Python 3.12 + API venv | Done — Python 3.12.10 in `apps/api/.venv` |
| 0.3 | Pinned dependency manifests | Done — `apps/api/pyproject.toml` (source), `apps/api/requirements.txt` (131-line freeze) |
| 0.4 | FastAPI `/health` + CORS | Done — `apps/api/{main,config,models}.py`, `apps/api/routers/meta.py` |
| 0.5 | Next.js 15 + TypeScript + Tailwind v4 | Done — `apps/web` |
| 0.6 | Black shell | Done — header, headline, 3 example chips, disabled composer, disclaimer |
| 0.7 | Env templates and ignores | Done — `.env.example`, ignored local `.env`, `.gitignore` |
| 0.8 | Pytest smoke tests | Done — 5 tests in `apps/api/tests/test_api.py` |
| 0.9 | Optional git init + first commit | Done — repository initialized on `master`, first commit at phase close |

## Gate checklist

- [x] **API starts:** `GET http://localhost:8000/health` → `200`
  `{"status":"ok","model_loaded":false,"index_count":0,"corpus_date":null}`
- [x] **Web starts:** `GET http://localhost:3000` → `200` with the expected shell content
- [x] **Shell:** computed `body` background `rgb(0, 0, 0)`, `h1` colour `rgb(255, 255, 255)`,
  headline `Ask the facts. Skip the noise.`, 3 example chips, disabled composer with
  `Ask about expense ratio, exit load, SIP…`, visible `Facts-only. No investment advice.`
- [x] **Responsive:** at 360×800, 768×900 and 1440×900 the footer sits at the viewport
  bottom (`footer_bottom_gap_px = 0.0`) with no horizontal overflow.
- [x] **Secrets:** `.env` is ignored (`git check-ignore` confirms), the committed template
  has an empty `GEMINI_API_KEY`, and no `GEMINI_*`/`CHROMA_*` names appear in
  `apps/web/.next`.
- [x] **Tests:** `5 passed in 1.26s` — health payload, allowed origin, rejected origin,
  six-URL allowlist, valid Gemini model.
- [x] **CORS:** allowed origin returns `Access-Control-Allow-Origin: http://localhost:3000`;
  `http://evil.example` receives no allow-origin header; preflight `OPTIONS` → `200`.

## Evidence

| Artifact | Path |
|---|---|
| Health model and route | `apps/api/models.py`, `apps/api/routers/meta.py` |
| Config and six-source allowlist | `apps/api/config.py` |
| CORS and app factory | `apps/api/main.py` |
| Smoke tests | `apps/api/tests/test_api.py` |
| Web shell | `apps/web/app/{page,layout}.tsx`, `apps/web/app/globals.css` |
| Env template | `.env.example` |
| Ignores | `.gitignore` |
| Pinned snapshot | `apps/api/requirements.txt` |
| Screenshots | `docs/phase-reports/phase-0-web-{360,768,1440}.png` |

No performance numbers, PII, real secrets, or non-allowlisted URLs were added. The six
allowlisted source URLs are asserted by `test_source_allowlist_is_exactly_six_urls`.

## Known deviations

1. **Python installation path.** `winget` is absent on this machine. The official
   `python-3.12.10-amd64.exe` installer ran but did not expose `venv`/`ensurepip`; the
   base interpreter used for the venv is the Python 3.12.10 NuGet layout under
   `%LOCALAPPDATA%\Programs\Python\Python312-full`. The product venv itself is normal
   and reports Python 3.12.10. A clean machine should use the standard Python 3.12
   installer (or `winget`) and repeat `python -m venv apps\api\.venv`.
2. **Next.js patch level.** The scaffold started on `15.3.3`, which npm flags for
   CVE-2025-66478. It was upgraded to `15.5.29` within the PRD-mandated Next.js 15
   major. Tailwind resolved to 4.3.5.
3. **`torch` CPU wheel.** `requirements.txt` freezes `torch==2.15.0+cpu`. Reinstalling
   from the snapshot needs the CPU index:
   `pip install -r apps/api/requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu`.
4. **`npm audit`.** Three advisories remain in the Next 15 build toolchain
   (`postcss`, plus `sharp`, which the shell does not use). Their suggested fix is
   Next 16, outside the pinned major; revisit in Phase 8.
5. **Phase scope.** Phase 0 intentionally has no `/chat`, `/search`, corpus, or index.
   `/health` is the only API route and the web shell makes no network calls.

## Next phase ready

**Yes.** Phase 1 is complete and Phase 0's gate passes. Proceed to Phase 2 — Loading:
fetch the six allowlisted URLs into `data/raw`, emit `documents.jsonl` and
`manifest.json`, and verify facts/scheme, provenance, and the absence of performance
fields.
