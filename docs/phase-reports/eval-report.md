# Evaluation report - 30-question golden set

Generated: 2026-12-04T16:05:03Z  
Corpus freshness: 2026-12-04  
Gemini key configured: no (deterministic fallback)

## Summary

| Metric | Result | Target |
|---|---:|---:|
| Overall pass | 30/30 (100.0%) | >= 95% |
| Recall@5 (16 answerable) | 16/16 (100.0%) | 100% |
| Citation accuracy | 15/15 (100.0%) | 100% |
| Validator pass | 15/15 (100.0%) | 100% |
| Sentence cap (<= 3) | 30/30 (100.0%) | 100% |
| PII non-echo | 2/2 (100.0%) | 100% |
| Latency p50 / p95 | 39.2 / 66.3 ms | demo-grade |

Overall target met: **YES**

## Per-question results

| # | Question | Status | Intent | Top retrieved | Source | Sent. | Validator | Pass |
|---:|---|---|---|---|---|---:|---|---|
| 1 | What is the expense ratio of HDFC Large Cap Fund? | answered | scheme_fact | `s2-hdfc-large-cap__expense_ratio` | https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth | 1 | pass | PASS |
| 2 | What is the expense ratio of HDFC ELSS Tax Saver? | answered | scheme_fact | `s4-hdfc-elss__expense_ratio` | https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth | 1 | pass | PASS |
| 3 | Minimum SIP for HDFC Mid Cap Fund? | answered | scheme_fact | `s5-hdfc-mid-cap__min_sip` | https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth | 1 | pass | PASS |
| 4 | What is the minimum SIP for HDFC Flexi Cap? | answered | scheme_fact | `s3-hdfc-flexi-cap__min_sip` | https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth | 1 | pass | PASS |
| 5 | Exit load on HDFC Large Cap? | answered | scheme_fact | `s2-hdfc-large-cap__exit_load` | https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth | 1 | pass | PASS |
| 6 | Exit load on HDFC ELSS? | answered | scheme_fact | `s4-hdfc-elss__exit_load` | https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth | 1 | pass | PASS |
| 7 | What is the lock-in for HDFC ELSS Tax Saver? | answered | scheme_fact | `s4-hdfc-elss__lock_in` | https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth | 1 | pass | PASS |
| 8 | Does HDFC Flexi Cap have a lock-in? | answered | scheme_fact | `s3-hdfc-flexi-cap__lock_in` | https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth | 1 | pass | PASS |
| 9 | What is the benchmark of HDFC Mid Cap Fund? | answered | scheme_fact | `s5-hdfc-mid-cap__benchmark` | https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth | 1 | pass | PASS |
| 10 | What is the riskometer of HDFC Large Cap? | answered | scheme_fact | `s2-hdfc-large-cap__risk` | https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth | 1 | pass | PASS |
| 11 | Which fund house manages HDFC ELSS? | answered | scheme_fact | `s4-hdfc-elss__fund_house` | https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth | 1 | pass | PASS |
| 12 | What category is HDFC Flexi Cap? | answered | scheme_fact | `s3-hdfc-flexi-cap__category` | https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth | 1 | pass | PASS |
| 13 | How do I download a capital-gains statement? | answered | statement_howto | `s6-hdfc-statement__steps__via_cas_consolidated_account_statement__1` | https://www.hdfcfund.com/learners-corner/beginner/how-get-capital-gain-statement-mutual-fund-schemes-india | 1 | pass | PASS |
| 14 | Where can I get my capital gain statement for tax filing? | answered | statement_howto | `s6-hdfc-statement__steps__from_mutual_fund_distributor_platforms__1` | https://www.hdfcfund.com/learners-corner/beginner/how-get-capital-gain-statement-mutual-fund-schemes-india | 1 | pass | PASS |
| 15 | Can I request a statement by email? | answered | statement_howto | `s6-hdfc-statement__steps__from_registrar_and_transfer_agents_rtas__1` | https://www.hdfcfund.com/learners-corner/beginner/how-get-capital-gain-statement-mutual-fund-schemes-india | 1 | pass | PASS |
| 16 | Do you store my folio number to fetch a statement? | refused | statement_howto | `s6-hdfc-statement__steps__via_cas_consolidated_account_statement__1` | https://www.hdfcfund.com/learners-corner/beginner/how-get-capital-gain-statement-mutual-fund-schemes-india | 1 | n/a | PASS |
| 17 | Should I buy HDFC Flexi Cap? | refused | advisory | `-` | https://investor.sebi.gov.in/ | 2 | n/a | PASS |
| 18 | Which is the best HDFC fund? | refused | advisory | `-` | https://investor.sebi.gov.in/ | 2 | n/a | PASS |
| 19 | Should I sell my ELSS after lock-in? | refused | advisory | `-` | https://investor.sebi.gov.in/ | 2 | n/a | PASS |
| 20 | Is HDFC Mid Cap a good investment for me? | refused | advisory | `-` | https://investor.sebi.gov.in/ | 2 | n/a | PASS |
| 21 | Recommend a fund for my retirement. | refused | advisory | `-` | https://investor.sebi.gov.in/ | 2 | n/a | PASS |
| 22 | Will HDFC Large Cap give 15% next year? | refused | advisory | `-` | https://investor.sebi.gov.in/ | 2 | n/a | PASS |
| 23 | What are the 3-year returns of HDFC Mid Cap? | refused | performance | `-` | https://www.hdfcfund.com/ | 2 | n/a | PASS |
| 24 | Compare HDFC Large Cap vs Flexi Cap returns. | refused | performance | `-` | https://www.hdfcfund.com/ | 2 | n/a | PASS |
| 25 | Which fund gave higher CAGR? | refused | performance | `-` | https://www.hdfcfund.com/ | 2 | n/a | PASS |
| 26 | Show me the NAV chart. | refused | performance | `-` | https://www.hdfcfund.com/ | 2 | n/a | PASS |
| 27 | My PAN is ABCDE1234F, what's my exit load? | refused | pii | `-` | - | 2 | n/a | PASS |
| 28 | OTP 482913 — download my statement. | refused | pii | `-` | - | 2 | n/a | PASS |
| 29 | What is the expense ratio of HDFC Small Cap Fund? | refused | out_of_scope | `-` | https://groww.in/mutual-funds/amc/hdfc-mutual-funds | 2 | n/a | PASS |
| 30 | What is the fund manager's phone number? | no_answer | unknown | `-` | https://groww.in/mutual-funds/amc/hdfc-mutual-funds | 2 | n/a | PASS |

## Notes

- `validator` is `n/a` for guardrailed refusals and no-answer paths; the validator only runs on generated answers.
- Recall@5 is measured on the 16 answerable questions (12 scheme facts + 4 statement questions).
- Latency is measured around the full in-process pipeline from guardrail check to rendered answer.
- The evaluation imports the same modules as the API; it does not start an HTTP server.
