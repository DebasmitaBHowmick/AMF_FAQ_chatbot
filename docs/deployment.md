# Deployment runbook — Vercel (web) + Railway (API)

The web app is stateless and belongs on Vercel. The API needs Python, 72
indexed vectors, and the MiniLM model, so it runs as a Docker service on
Railway. The browser only talks to Vercel; Vercel's `/api/*` rewrite proxies
to Railway, so no browser CORS changes are required.

```
Browser ──▶ Vercel (Next.js, same-origin /api/*) ──▶ Railway (FastAPI + Chroma + MiniLM)
```

> **Verified 2026-12-05:** API at
> `https://amffaqchatbot-production-52608006.up.railway.app` returns
> `index_count: 72` and passes the factual, performance, advisory and PII
> paths. Web at `https://indmoney-mf-facts.vercel.app` serves the same UI copy,
> answers through the `/api/*` proxy, and persists history in localStorage.

## 0. Prerequisites

- GitHub repository with this project pushed.
- Railway account (Hobby or trial) and Vercel account.
- `GEMINI_API_KEY` from Google AI Studio (optional — without it the API uses
  the deterministic grounded fallback).
- The index artifacts committed to git (`data/processed/` and
  `data/chroma/`). They are gitignored by pattern, so they were force-added
  once and are now tracked; a fresh clone contains them.

## 1. Index artifacts in git

`data/processed/` (~62 KB) and `data/chroma/` (~1.1 MB) are required at
runtime and are already tracked (force-added past the ignore rules). Verify:

```powershell
git ls-tree -r --name-only origin/main -- data/processed data/chroma
```

`data/raw/` stays out of git and out of the image. To rebuild the index:

```powershell
python scripts/load.py
python scripts/chunk.py
python scripts/build_index.py
git add -f data/processed data/chroma
git commit -m "Rebuild index"
git push origin main
```

Railway rebuilds the image on push; the web app is unaffected.

## 2. Deploy the API on Railway

1. **New Project → Deploy from GitHub repo** and pick the repository.
2. Railway reads `railway.json` and builds the root `Dockerfile`.
3. Set variables (Service → **Variables**):

   | Variable | Value | Required |
   |---|---|---|
   | `GEMINI_MODEL` | `gemini-2.5-flash` | Yes — startup fails without it |
   | `GEMINI_API_KEY` | your key | No — fallback works without it |
   | `CHROMA_DIR` | `./data/chroma` | No (default) |
   | `CHROMA_COLLECTION` | `hdfc_mf_facts_v1` | No (default) |
   | `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | No (default) |
   | `HDFC_FACTSHEET_URL` | `https://www.hdfcfund.com/` | No (default) |

   Do **not** set `PORT`; Railway injects it.

4. **Settings → Resources**: at least **1 GB RAM**, preferably **2 GB**.
   Loading torch + MiniLM + Chroma in 512 MB will OOM.
5. **Settings → Networking → Generate Domain**. This creates a hostname with a
   random suffix, e.g.
   `https://amffaqchatbot-production-52608006.up.railway.app`. Use the URL the
   dashboard or `railway domain` prints, not one guessed from the service
   name: an unregistered name returns Railway's `404 x-railway-fallback`.
6. **Match the domain's target port to the app.** Uvicorn logs
   `Uvicorn running on http://0.0.0.0:8080` because Railway injects `PORT`.
   A freshly generated domain defaults to `5050`, so `/health` returns 502
   until you change it:

   ```powershell
   railway domain update <host> --port 8080
   ```

7. Wait for the healthcheck (`/health`) to go green. First build takes several
   minutes (torch + model download); later builds are cached.
8. Verify:

   ```powershell
   curl https://<railway-domain>/health
   # {"status":"ok","model_loaded":true,"index_count":72,"corpus_date":"..."}
   ```

   `model_loaded` is a proxy for `index_count > 0`; the MiniLM weights load
   lazily on the first `/chat` or `/search` call. The image has them cached,
   so that first call costs a few seconds, not a download.

Region: choose the Railway region closest to your Vercel region (e.g.
`us-east4` with Vercel `iad1`).

## 3. Deploy the web app on Vercel

1. **Add New → Project → Import** the same repository.
2. Configure:
   - **Root Directory**: `apps/web` (there is no root `package.json`).
   - **Framework Preset**: Next.js (auto-detected).
   - **Install Command**: `npm install`
   - **Build Command**: `npm run build`
   - **Node.js Version**: 20.x or 22.x.
3. **Environment Variables** (Production + Preview):

   | Variable | Value |
   |---|---|
   | `API_BASE_URL` | `https://<railway-domain>` (no trailing slash) |

   `next.config.ts` reads this at **build time** to generate the rewrite.
   Changing it later requires a **redeploy**, not just a restart.
4. Deploy, then open the Vercel URL.

Current production project: `indmoney-mf-facts` at
`https://indmoney-mf-facts.vercel.app`, Root Directory `apps/web`, Git branch
`main`, Node.js 26.x, region `iad1`. The project is Git-connected, so pushes
to `main` deploy automatically.

The browser calls `/api/chat` on the Vercel origin; Vercel proxies it to
`https://<railway-domain>/chat`. Because the proxy is server-side, the API's
hardcoded `FRONTEND_ORIGIN = http://localhost:3000` does not block it.

## 4. Post-deploy checks

```powershell
# API
curl https://<railway-domain>/health
curl https://<railway-domain>/meta/corpus
curl -X POST https://<railway-domain>/chat `
  -H "Content-Type: application/json" `
  -d '{\"message\":\"What is the expense ratio of HDFC Flexi Cap Fund?\"}'

# Web
curl -I https://<vercel-domain>/
```

In the browser:

- Ask a chip question → answer has one source link and
  `Last updated from sources: ...`.
- Reload → sidebar history survives (localStorage only).
- Ask an advisory or PAN question → refusal copy, no PAN echoed.
- Test 360×640, 768×1024, 1440×900.

## 5. Updating the corpus or code

- **Code only:** push to GitHub; both services redeploy.
- **Index rebuild:** run `scripts/load.py`, `scripts/chunk.py`,
  `scripts/build_index.py` locally, commit `data/processed/` and
  `data/chroma/` with `git add -f`, then push. Railway rebuilds the image.
- **Env change:** Railway restarts automatically; Vercel needs a redeploy for
  `API_BASE_URL`.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Railway build fails on `torch==2.15.0+cpu` | The Dockerfile must keep `--extra-index-url https://download.pytorch.org/whl/cpu`. |
| API crashes: `GEMINI_MODEL must be set` | Add `GEMINI_MODEL=gemini-2.5-flash` to Railway variables. |
| `/health` shows `index_count: 0` | Index artifacts missing from the image. `git add -f data/processed data/chroma` and push. |
| Vercel shows “couldn't reach the facts service” | `API_BASE_URL` wrong/empty, or set after the last build. Fix and redeploy. |
| Vercel 504 on `/api/chat` | Railway cold start or slow Gemini call. Warm `/search` after deploy; retry. Hobby Vercel limits proxy duration. |
| Railway OOM / restarts | Raise memory to 2 GB; keep `OMP_NUM_THREADS=1` (already set). |
| Railway deployment `SUCCESS` but every path returns 502 | The public domain's target port does not match the injected `PORT` (8080). `railway domain update <host> --port 8080`. |
| Domain returns `404 {"code":404,"message":"Application not found"}` with `x-railway-fallback: true` | The hostname is not attached to any service. Generate the domain on the deployed service and use the printed URL; predicted names are unregistered. |
| Railway warns `Config as Code (railway.json) is deprecated` | Harmless until 2027-01-01. Migrate later with `railway config migrate`. |
| Sidebar empty after refresh | localStorage is per-browser and per-origin; expected. Private mode blocks it. |
| CORS error in console | Only happens if the browser calls Railway directly. Route through `/api/*` or make `FRONTEND_ORIGIN` configurable. |

## Notes

- No Railway volume is needed: the index and model are baked into the image,
  and `/feedback` stores nothing.
- Conversation history is browser-only (`localStorage`); it never reaches
  Railway or Vercel and is not shared across devices.
- `GEMINI_API_KEY` is optional; without it answers use the offline
  S6-grounded fallback.
