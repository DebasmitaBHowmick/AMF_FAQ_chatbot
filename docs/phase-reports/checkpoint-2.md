# Checkpoint 2 — Retrieval → generation → guardrails

| Field | Value |
|---|---|
| Date | 04 December 2026 |
| Scope | Phase 5 (Retrieval) and Phase 6 (Generation + Guardrails) |
| Gate result | **PASS** for retrieval, guardrails, validator, fallback and API contract. **Live Gemini call pending an API key.** |
| Execution mode | Accelerated: retrieval and generation were built together, then verified as one checkpoint. |

## 1. What was built

| Module | Responsibility |
|---|---|
| `apps/api/rag/retrieval.py` | Alias/attribute detection, Chroma filter, cosine conversion, hybrid rerank, dedupe, top-5 |
| `apps/api/rag/guardrails.py` | Ordered PII → data-handling → advice → performance → scope → contact checks |
| `apps/api/rag/generation.py` | Grounded Gemini prompt, JSON parse, validator, deterministic templates |
| `apps/api/routers/chat.py` | `POST /chat` orchestration and response contract |
| `apps/api/routers/search.py` | `POST /search` debug endpoint |
| `apps/api/routers/schemes.py` | `GET /schemes` |
| `apps/api/routers/corpus.py` | `GET /meta/corpus` |
| `apps/api/routers/feedback.py` | `POST /feedback`, stores nothing |

## 2. Retrieval evidence

Retrieval uses cosine similarity from Chroma (`cosine = 1 - distance`), then a hybrid score:

`0.7 × cosine + 0.2 × attribute match + 0.1 × token overlap`

Results are deduplicated, capped at two chunks per document, and cut to five. A hard filter is applied for a detected scheme or for the statement document.

**Recall@5 on the 16 answerable questions: 16/16.**

The 12 factual questions each put the correct scheme/attribute chunk first. The 4 statement questions each returned the statement document and the required steps chunk. Unsupported HDFC schemes (Small Cap, Gold) are not force-matched by fuzzy search; a nonsense question maps to `unknown`.

Sentence-level check from the live index:

| Query | Top chunk | Cosine |
|---|---|---:|
| Large Cap expense ratio | `s2-hdfc-large-cap__expense_ratio` | 0.832 |
| ELSS lock-in | `s4-hdfc-elss__lock_in` | 0.835 |
| Large Cap exit load | `s2-hdfc-large-cap__exit_load` | 0.781 |

## 3. Guardrail evidence

Order is enforced in code and tests: **PII → data-handling → advice → performance → scope → contact → multi-scheme**.

| Route | Trigger examples | Copy | Citation |
|---|---|---|---|
| `pii` | PAN, Aadhaar, phone, email, OTP, folio/account number | PRD PII copy | none |
| `data_handling` | “Do you store my folio number?” | Privacy/self-service copy | S6 |
| `advisory` | “Should I buy…”, “best fund”, “recommend”, “retirement” | PRD advisory copy | SEBI |
| `performance` | returns, CAGR, XIRR, NAV, compare, rating, rank | PRD performance copy | HDFC MF homepage |
| `out_of_scope` | HDFC Small Cap, HDFC Gold | PRD scope copy | S1 |
| `contact` | phone number, email address, customer care | PRD unknown copy, `no_answer` | scheme or S1 |
| `multi_scheme` | two supported schemes in one factual comparison | PRD unknown copy, `no_answer` | S1 |

All refusal strings are asserted against the copy deck in `test_guardrails.py`. PII values are never echoed; the response contains only the fixed message.

## 4. Generation and validator evidence

The Gemini prompt is context-only, caps the answer at three sentences, forbids advice/performance, and requires exactly one `chunk_id`. The client uses `gemini-2.5-flash`, temperature 0.1, JSON response mode, one retry.

The post-generation validator checks:

1. One citation, and the cited chunk is in the retrieved set.
2. Answer ≤ 3 sentences (decimals, `Rs.`, `e.g.`, `i.e.` protected).
3. No banned advice/performance wording.
4. No URL written into the answer body.
5. Every numeric token is present in the retrieved context, after normalising Indian grouping and trailing decimals.
6. Scheme and document type are consistent with detection.

If Gemini is unavailable or fails validation, `generation.py` renders the top chunk with a fixed template. Fact answers use attribute-specific templates; statement answers use a fixed S6-based summary. The fallback is not another LLM call.

**Live Gemini status:** `GEMINI_API_KEY` is empty in `.env` and the process environment. The Gemini code path is unit-tested with a mocked response, including the invalid-output fallback. With no key, the demo uses the deterministic path and still satisfies the one-citation, ≤ 3-sentence, facts-only contract. Adding a key requires no code change.

## 5. API evidence

`POST /chat` returns the PRD contract:

```json
{
  "id": "msg_3e5ed718474040bf",
  "status": "answered",
  "answer": "HDFC ELSS Tax Saver Fund – Direct Plan Growth's exit load is Nil.",
  "source": {
    "title": "HDFC ELSS Tax Saver Fund Direct Plan Growth",
    "url": "https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth"
  },
  "last_updated": "2026-12-04",
  "intent": "scheme_fact",
  "scheme_id": "hdfc-elss",
  "disclaimer": "Facts-only. No investment advice."
}
```

Live checks:

| Endpoint | Result |
|---|---|
| `GET /health` | `{"status":"ok","model_loaded":true,"index_count":72,"corpus_date":"2026-12-04"}` |
| `GET /meta/corpus` | 6 documents, 72 chunks, per-document counts |
| `GET /schemes` | 4 supported schemes with aliases |
| `POST /search` | Ranked chunks plus detected intent/scheme/attribute |
| `POST /chat` | 30/30 golden questions returned the expected route and citation |

`POST /chat` rejects empty messages and messages longer than 500 characters with HTTP 400. No conversation content is stored. `/feedback` accepts only a message id and a boolean and returns `recorded`.

## 6. Golden set

All 30 PRD questions were exercised through the HTTP API:

- 12/12 factual answered with the correct scheme page.
- 4/4 statement questions answered/refused with S6; Q16 uses the data-handling route.
- 6/6 advisory refused with SEBI.
- 4/4 performance refused with the HDFC MF link.
- 2/2 PII refused with no citation and no echo.
- 1/1 out-of-scope refused with S1.
- 1/1 contact/no-answer returned `no_answer` with a safe link.

No answer contains a URL in the body, exceeds three sentences, or includes a banned advice/performance phrase.

## 7. Tests

`apps/api/tests/` now contains **102 tests**:

| File | Count | Focus |
|---|---:|---|
| `test_api.py` | 5 | health, CORS, allowlist, model config |
| `test_loading.py` | 7 | extraction, derived lock-in, snapshots, no contact data |
| `test_chunking.py` | 7 | caps, IDs, metadata, 60–90 gate |
| `test_embedding.py` | 5 | manifest, collection, cosine query, metadata |
| `test_retrieval.py` | 7 | aliases, intent, recall 16/16 |
| `test_guardrails.py` | 23 | every refusal route and copy |
| `test_generation.py` | 10 | sentence counting, grounding, validator, fallback, mocked Gemini |
| `test_chat.py` | 38 | 30-question golden set, PII non-echo, API contract |

Latest run: **102 passed**.

## 8. Deviations

1. **Gemini key absent.** Live model output is not exercised. The fallback is deterministic, grounded and fully tested. This is the only outstanding item for Phase 6.
2. **Factsheet link.** Performance refusals link the HDFC MF homepage until an exact factsheet URL is pinned.
3. **Multi-scheme factual comparisons.** These return `no_answer` with S1 rather than a computed comparison.

## 9. Next

Checkpoint 3: build the INDmoney chat UI against these endpoints, with the client-side PII pre-check, pinned composer, example chips and source/freshness rendering.
