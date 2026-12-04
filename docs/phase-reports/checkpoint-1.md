# Checkpoint 1 — Corpus → chunks → index

| Field | Value |
|---|---|
| Date | 04 December 2026 |
| Scope | Phase 2 (Loading), Phase 3 (Chunking), Phase 4 (Embedding) |
| Gate result | **PASS** |
| Execution mode | Accelerated: the three phases were built and verified continuously, then recorded here as one checkpoint. This is not a claim that separate gates ran in sequence. |

## 1. What was built

| Phase | Module | CLI | Artifact |
|---|---|---|---|
| Loading | `apps/api/rag/loading.py` | `scripts/load.py` | `data/raw/*`, `data/processed/documents.jsonl`, `data/processed/manifest.json` |
| Chunking | `apps/api/rag/chunking.py` | `scripts/chunk.py` | `data/processed/chunks.jsonl`, `docs/chunk-review.md` |
| Embedding | `apps/api/rag/embedding.py` | `scripts/build_index.py` | `data/chroma/`, `data/chroma/build_manifest.json` |

The runtime API never imports a fetch function. Network access exists only in the build CLI.

## 2. Loading evidence

All six allowlisted URLs were fetched once and snapshotted before parsing. Groww pages used `httpx` with a browser User-Agent. The HDFC page returns **403** to plain HTTP, so it used Playwright with the locally installed Chrome channel; Playwright's bundled Chromium also received 403.

| Doc | Type | HTTP | Bytes | Core facts | Sections | Chars |
|---|---|---:|---:|---:|---:|---:|
| `s1-hdfc-amc` | AMC | 200 | 252,391 | 3 | 2 | 584 |
| `s2-hdfc-large-cap` | scheme | 200 | 463,103 | 10 | 3 | 549 |
| `s3-hdfc-flexi-cap` | scheme | 200 | 508,706 | 10 | 3 | 584 |
| `s4-hdfc-elss` | scheme | 200 | 462,243 | 10 | 3 | 599 |
| `s5-hdfc-mid-cap` | scheme | 200 | 500,648 | 10 | 3 | 549 |
| `s6-hdfc-statement` | statement | 200 | 181,663 | 0 | 10 | 2,732 |

Six documents were written, each with source URL, SHA-256, fetch timestamp, facts and sections. All four schemes have the full PRD core-fact set: expense ratio, exit load, minimum SIP, minimum lumpsum, lock-in, risk, benchmark, category, fund house and AUM.

Structured Groww values came from `mfServerSideData` in `__NEXT_DATA__`; the riskometer and launch date were read from visible text. Performance fields, holdings, NAV and peer comparisons were excluded. The statement page kept its Introduction / What / Why / How / four methods / Points / Conclusion sections and stopped before the FAQ and contact blocks.

Derived facts: `lock_in = "Not applicable"` is emitted only for the three non-ELSS schemes and is tagged `derived: true` with `derivation: "absence:no_lock_in"`. ELSS keeps its source value of `3 years`.

## 3. Chunking evidence

`scripts/chunk.py` produced **72 chunks**: 48 fact, 20 prose, 4 steps.

- Fact cap 300 chars (observed max 179).
- Prose cap 600 chars (observed max 589).
- Steps cap 700 chars (observed max 356).
- Unique IDs across all chunks; duplicate IDs are a hard build error.
- Fact text uses the PRD form: breadcrumb + `Attribute: … Value: … Applies to: …`.
- Statement chunks omit `scheme_id`, `scheme_name` and `attribute` because Chroma metadata cannot hold null.
- Every chunk carries `source_url`, `source_title`, `fetched_at`, `doc_type`, `chunk_type` and `section`.

The 10-chunk human review sheet is at `docs/chunk-review.md`; every sampled chunk is understandable without opening the source page.

## 4. Index evidence

| Field | Value |
|---|---|
| Collection | `hdfc_mf_facts_v1` |
| Distance | cosine |
| Dimension | 384 |
| Model | `sentence-transformers/all-MiniLM-L6-v2` (CPU) |
| Chunks indexed | 72 |
| `corpus_sha256` | `a8f7dc492c42a10b27a1a3c8583f65da7fe2c3288dc36cdcdd3b4a9f4de3717c` |
| Built at | `2026-12-04T15:47:34Z` |

A smoke query for the Large Cap expense ratio returned `s2-hdfc-large-cap__expense_ratio` as the nearest chunk.

## 5. Gate checks

| Check | Result |
|---|---|
| Exactly six allowlisted URLs; no internal-link crawling | PASS — manifest contains exactly the six URLs |
| Raw snapshot before parsing, with hash and byte count | PASS |
| Each scheme has the core facts, or a documented derivation | PASS — 10/10 core facts per scheme |
| No performance, NAV, rating, holdings or contact data in the index | PASS — excluded in the extractor |
| Chunk count inside 60–90 | PASS — 72 |
| Caps and unique IDs | PASS |
| Index count equals chunk count | PASS — 72 = 72 |
| Tests | PASS — loading, chunking and embedding suites |

## 6. Deviations

1. **S6 transport:** `www.hdfcfund.com` blocks plain HTTP and Playwright's bundled Chromium with 403. The approved workaround is headless Playwright using the installed Chrome channel. The final URL redirects to `/learn/blog/how-get-capital-gain-statement-mutual-fund-schemes-india`; the canonical allowlisted URL is stored as the source.
2. **Factsheet URL:** the PRD leaves the exact factsheet URL open. Performance refusals currently link `https://www.hdfcfund.com/` (HDFC MF homepage), configurable through `HDFC_FACTSHEET_URL`. This is recorded, not hidden.
3. **Launch date:** Groww's `launch_date` field (`01-Jan-2013`) conflicts with visible text. The visible sentence “made available to investors on 10 Dec 1999” is used.
4. **AMC about text:** ranking/profit claims were removed during sanitisation; only neutral AMC facts remain.

## 7. Reproduction

```powershell
apps/api/.venv/Scripts/python.exe scripts/load.py --refresh       # or --from-snapshot
apps/api/.venv/Scripts/python.exe scripts/chunk.py
apps/api/.venv/Scripts/python.exe scripts/build_index.py
apps/api/.venv/Scripts/python.exe -m pytest -q
```

## 8. Next

Checkpoint 2: retrieval → generation → guardrails.
