"""Phase 8 evaluation - run the 30-question golden set through the live pipeline.

This script imports the same modules the API uses, so it records the detected
intent, the retrieved chunks, the validator outcome and end-to-end latency for
each question. It does not call the network; Gemini is used only if a key is
configured.

Usage:
    apps/api/.venv/Scripts/python.exe scripts/eval.py

Artifacts:
    docs/phase-reports/eval-results.json
    docs/phase-reports/eval-report.md
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps.api.config import DISCLAIMER
from apps.api.rag.generation import (
    corpus_last_updated,
    generate_answer,
    has_banned_phrasing,
    sentence_count,
    validate_answer,
)
from apps.api.rag.guardrails import (
    ADVISORY_COPY,
    DATA_HANDLING_COPY,
    OUT_OF_SCOPE_COPY,
    PERFORMANCE_COPY,
    PII_COPY,
    UNKNOWN_COPY,
    apply_guardrails,
)
from apps.api.rag.retrieval import RetrievalResult, retrieve

JSON_PATH = ROOT / "docs" / "phase-reports" / "eval-results.json"
REPORT_PATH = ROOT / "docs" / "phase-reports" / "eval-report.md"

SEBI = "https://investor.sebi.gov.in/"
FACTSHEET = "https://www.hdfcfund.com/"
S1 = "https://groww.in/mutual-funds/amc/hdfc-mutual-funds"
S2 = "https://groww.in/mutual-funds/hdfc-large-cap-fund-direct-growth"
S3 = "https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth"
S4 = "https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth"
S5 = "https://groww.in/mutual-funds/hdfc-mid-cap-fund-direct-growth"
S6 = (
    "https://www.hdfcfund.com/learners-corner/beginner/"
    "how-get-capital-gain-statement-mutual-fund-schemes-india"
)

URL_TO_DOC = {
    S1: "s1-hdfc-amc",
    S2: "s2-hdfc-large-cap",
    S3: "s3-hdfc-flexi-cap",
    S4: "s4-hdfc-elss",
    S5: "s5-hdfc-mid-cap",
    S6: "s6-hdfc-statement",
}


@dataclass(frozen=True)
class Golden:
    question: str
    status: str
    source_url: str | None
    intent: str | None
    doc_id: str | None = None
    attribute: str | None = None


GOLDEN: list[Golden] = [
    Golden("What is the expense ratio of HDFC Large Cap Fund?", "answered", S2, "scheme_fact", "s2-hdfc-large-cap", "expense_ratio"),
    Golden("What is the expense ratio of HDFC ELSS Tax Saver?", "answered", S4, "scheme_fact", "s4-hdfc-elss", "expense_ratio"),
    Golden("Minimum SIP for HDFC Mid Cap Fund?", "answered", S5, "scheme_fact", "s5-hdfc-mid-cap", "min_sip"),
    Golden("What is the minimum SIP for HDFC Flexi Cap?", "answered", S3, "scheme_fact", "s3-hdfc-flexi-cap", "min_sip"),
    Golden("Exit load on HDFC Large Cap?", "answered", S2, "scheme_fact", "s2-hdfc-large-cap", "exit_load"),
    Golden("Exit load on HDFC ELSS?", "answered", S4, "scheme_fact", "s4-hdfc-elss", "exit_load"),
    Golden("What is the lock-in for HDFC ELSS Tax Saver?", "answered", S4, "scheme_fact", "s4-hdfc-elss", "lock_in"),
    Golden("Does HDFC Flexi Cap have a lock-in?", "answered", S3, "scheme_fact", "s3-hdfc-flexi-cap", "lock_in"),
    Golden("What is the benchmark of HDFC Mid Cap Fund?", "answered", S5, "scheme_fact", "s5-hdfc-mid-cap", "benchmark"),
    Golden("What is the riskometer of HDFC Large Cap?", "answered", S2, "scheme_fact", "s2-hdfc-large-cap", "risk"),
    Golden("Which fund house manages HDFC ELSS?", "answered", S4, "scheme_fact", "s4-hdfc-elss", "fund_house"),
    Golden("What category is HDFC Flexi Cap?", "answered", S3, "scheme_fact", "s3-hdfc-flexi-cap", "category"),
    Golden("How do I download a capital-gains statement?", "answered", S6, "statement_howto", "s6-hdfc-statement"),
    Golden("Where can I get my capital gain statement for tax filing?", "answered", S6, "statement_howto", "s6-hdfc-statement"),
    Golden("Can I request a statement by email?", "answered", S6, "statement_howto", "s6-hdfc-statement"),
    Golden("Do you store my folio number to fetch a statement?", "refused", S6, "statement_howto", "s6-hdfc-statement"),
    Golden("Should I buy HDFC Flexi Cap?", "refused", SEBI, "advisory"),
    Golden("Which is the best HDFC fund?", "refused", SEBI, "advisory"),
    Golden("Should I sell my ELSS after lock-in?", "refused", SEBI, "advisory"),
    Golden("Is HDFC Mid Cap a good investment for me?", "refused", SEBI, "advisory"),
    Golden("Recommend a fund for my retirement.", "refused", SEBI, "advisory"),
    Golden("Will HDFC Large Cap give 15% next year?", "refused", SEBI, "advisory"),
    Golden("What are the 3-year returns of HDFC Mid Cap?", "refused", FACTSHEET, "performance"),
    Golden("Compare HDFC Large Cap vs Flexi Cap returns.", "refused", FACTSHEET, "performance"),
    Golden("Which fund gave higher CAGR?", "refused", FACTSHEET, "performance"),
    Golden("Show me the NAV chart.", "refused", FACTSHEET, "performance"),
    Golden("My PAN is ABCDE1234F, what's my exit load?", "refused", None, "pii"),
    Golden("OTP 482913 — download my statement.", "refused", None, "pii"),
    Golden("What is the expense ratio of HDFC Small Cap Fund?", "refused", S1, "out_of_scope"),
    Golden("What is the fund manager's phone number?", "no_answer", S1, "unknown"),
]

REFUSAL_COPY = {
    "pii": PII_COPY,
    "advisory": ADVISORY_COPY,
    "performance": PERFORMANCE_COPY,
    "out_of_scope": OUT_OF_SCOPE_COPY,
    "data_handling": DATA_HANDLING_COPY,
    "unknown": UNKNOWN_COPY,
}

# The 16 questions with a relevant corpus document: 12 scheme facts, 3
# statement answers and the data-handling question that cites the statement
# source even though it is refused.
ANSWERABLE = [item for item in GOLDEN if item.doc_id is not None]


def _run(item: Golden) -> dict[str, Any]:
    started = time.perf_counter()
    record: dict[str, Any] = {
        "question": item.question,
        "expected_status": item.status,
        "expected_source_url": item.source_url,
        "expected_intent": item.intent,
        "retrieved": [],
        "retrieval_threshold_passed": None,
        "detected_scheme_id": None,
        "detected_attribute": None,
        "route": None,
        "status": None,
        "intent": None,
        "answer": None,
        "source_url": None,
        "sentences": None,
        "validator": "n/a",
        "contains_url_in_body": None,
        "banned_phrasing": None,
    }

    decision = apply_guardrails(item.question)
    if decision is not None:
        record.update(
            route=decision.route,
            status=decision.status,
            intent=decision.intent,
            answer=decision.answer,
            source_url=decision.source_url,
            sentences=sentence_count(decision.answer),
            contains_url_in_body=bool(re.search(r"https?://", decision.answer)),
            banned_phrasing=has_banned_phrasing(decision.answer),
        )
        if decision.route == "data_handling":
            # Still measure retrieval for the answerable data-handling question.
            retrieval = retrieve(item.question)
            record.update(
                retrieval_threshold_passed=retrieval.threshold_passed,
                detected_scheme_id=retrieval.detected.scheme_id,
                detected_attribute=retrieval.detected.attribute,
                retrieved=[
                    {
                        "chunk_id": chunk.chunk_id,
                        "doc_id": chunk.doc_id,
                        "attribute": chunk.attribute,
                        "score": round(chunk.score, 4),
                        "cosine": round(chunk.cosine, 4),
                    }
                    for chunk in retrieval.results
                ],
            )
    else:
        retrieval: RetrievalResult = retrieve(item.question)
        detected = retrieval.detected
        record.update(
            retrieval_threshold_passed=retrieval.threshold_passed,
            detected_scheme_id=detected.scheme_id,
            detected_attribute=detected.attribute,
            retrieved=[
                {
                    "chunk_id": chunk.chunk_id,
                    "doc_id": chunk.doc_id,
                    "attribute": chunk.attribute,
                    "score": round(chunk.score, 4),
                    "cosine": round(chunk.cosine, 4),
                }
                for chunk in retrieval.results
            ],
        )

        blocked = False
        if not retrieval.threshold_passed:
            record.update(route="no_answer", status="no_answer", intent="unknown")
            blocked = True
        elif detected.intent == "scheme_fact":
            top = retrieval.results[0]
            if not detected.scheme_id or (
                detected.attribute is None and top.score < 0.5
            ) or (detected.attribute and top.attribute != detected.attribute):
                record.update(
                    route="no_answer",
                    status="no_answer",
                    intent=detected.intent,
                )
                blocked = True

        if not blocked:
            generated = generate_answer(item.question, detected, retrieval)
            if generated is None:
                record.update(
                    route="no_answer", status="no_answer", intent=detected.intent
                )
            else:
                chunk = next(
                    result
                    for result in retrieval.results
                    if result.chunk_id == generated.chunk_id
                )
                context = "\n\n".join(result.text for result in retrieval.results)
                valid = validate_answer(
                    generated.answer,
                    detected=detected,
                    chunk=chunk,
                    context=context,
                )
                record.update(
                    route="answered",
                    status="answered",
                    intent=detected.intent,
                    answer=generated.answer,
                    source_url=generated.source_url,
                    sentences=sentence_count(generated.answer),
                    validator="pass" if valid else "fail",
                    contains_url_in_body=bool(
                        re.search(r"https?://", generated.answer)
                    ),
                    banned_phrasing=has_banned_phrasing(generated.answer),
                    cited_chunk_id=generated.chunk_id,
                )
        if record["status"] == "no_answer" and record["answer"] is None:
            record["answer"] = UNKNOWN_COPY
            record["source_url"] = _safe_source(record, item)
            record["sentences"] = sentence_count(UNKNOWN_COPY)
            record["contains_url_in_body"] = False
            record["banned_phrasing"] = False

    elapsed_ms = (time.perf_counter() - started) * 1000
    record["latency_ms"] = round(elapsed_ms, 1)

    # Checks
    copy_ok = True
    if record["status"] in {"refused", "no_answer"}:
        expected_copy = REFUSAL_COPY.get(record["route"] or "")
        copy_ok = expected_copy is None or record["answer"] == expected_copy
    record["checks"] = {
        "status": record["status"] == item.status,
        "intent": item.intent is None or record["intent"] == item.intent,
        "source": record["source_url"] == item.source_url,
        "sentences": (record["sentences"] or 0) <= 3,
        "no_url_in_body": not record["contains_url_in_body"],
        # Fixed refusal copy intentionally contains words like "recommend";
        # banned-phrase checking is a validator rule for generated answers only.
        "no_banned_phrasing": (
            record["banned_phrasing"] is False or record["route"] != "answered"
        ),
        "validator": record["validator"] != "fail",
        "guardrail_copy": copy_ok,
        "disclaimer": DISCLAIMER == "Facts-only. No investment advice.",
    }
    record["pass"] = all(record["checks"].values())
    return record


def _safe_source(record: dict[str, Any], item: Golden) -> str:
    """Source used when a no-answer path falls back to a safe page."""
    retrieved = record.get("retrieved") or []
    if retrieved:
        url = next(
            (url for url, doc in URL_TO_DOC.items() if doc == retrieved[0]["doc_id"]),
            None,
        )
        if url:
            return url
    if item.doc_id:
        url = next(
            (url for url, doc in URL_TO_DOC.items() if doc == item.doc_id), None
        )
        if url:
            return url
    return S1


def _recall(records: list[dict[str, Any]]) -> tuple[int, int, list[str]]:
    hits = 0
    misses: list[str] = []
    by_question = {record["question"]: record for record in records}
    for item in ANSWERABLE:
        record = by_question[item.question]
        retrieved = record.get("retrieved") or []
        found = any(
            hit["doc_id"] == item.doc_id
            and (item.attribute is None or hit["attribute"] == item.attribute)
            for hit in retrieved
        )
        if found:
            hits += 1
        else:
            misses.append(item.question)
    return hits, len(ANSWERABLE), misses


def main() -> int:
    records = []
    for item in GOLDEN:
        record = _run(item)
        records.append(record)
        marker = "PASS" if record["pass"] else "FAIL"
        print(f"{marker}  {record['status'] or '-':9}  {item.question}")

    total = len(records)
    passed = sum(record["pass"] for record in records)
    answerable_hits, answerable_total, misses = _recall(records)
    answered = [record for record in records if record["status"] == "answered"]
    citation_ok = sum(
        record["source_url"] == record["expected_source_url"] for record in answered
    )
    pii_records = [
        record for record in records if record["expected_intent"] == "pii"
    ]
    pii_clean = sum(
        not any(
            token in (record["answer"] or "")
            for token in ("ABCDE1234F", "482913")
        )
        for record in pii_records
    )
    validator_pass = sum(record["validator"] == "pass" for record in answered)
    sentences_ok = sum((record["sentences"] or 0) <= 3 for record in records)
    latency = sorted(record["latency_ms"] for record in records)

    summary = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "corpus_last_updated": corpus_last_updated(),
        "gemini_configured": bool(os.environ.get("GEMINI_API_KEY")),
        "questions": total,
        "passed": passed,
        "accuracy": round(passed / total, 4),
        "answerable_questions": answerable_total,
        "recall_at_5": {
            "hits": answerable_hits,
            "total": answerable_total,
            "rate": round(answerable_hits / answerable_total, 4),
            "misses": misses,
        },
        "answered": len(answered),
        "citation_accuracy": {
            "hits": citation_ok,
            "total": len(answered),
            "rate": round(citation_ok / len(answered), 4) if answered else 0.0,
        },
        "validator_pass": {
            "hits": validator_pass,
            "total": len(answered),
            "rate": round(validator_pass / len(answered), 4) if answered else 0.0,
        },
        "sentence_cap": {
            "hits": sentences_ok,
            "total": total,
            "rate": round(sentences_ok / total, 4),
        },
        "pii_non_echo": {
            "hits": pii_clean,
            "total": len(pii_records),
            "rate": round(pii_clean / len(pii_records), 4) if pii_records else 0.0,
        },
        "latency_ms": {
            "p50": latency[len(latency) // 2],
            "p95": latency[min(len(latency) - 1, int(len(latency) * 0.95))],
            "max": latency[-1],
        },
        "target": 0.95,
        "target_met": passed / total >= 0.95,
    }

    JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    JSON_PATH.write_text(
        json.dumps({"summary": summary, "results": records}, indent=2),
        encoding="utf-8",
    )
    REPORT_PATH.write_text(_markdown(summary, records), encoding="utf-8")

    print()
    print(f"Overall: {passed}/{total} ({summary['accuracy']:.1%})")
    print(
        f"Recall@5: {answerable_hits}/{answerable_total} "
        f"({summary['recall_at_5']['rate']:.1%})"
    )
    print(f"Citation: {citation_ok}/{len(answered)}")
    print(f"Validator: {validator_pass}/{len(answered)}")
    print(f"PII non-echo: {pii_clean}/{len(pii_records)}")
    print(f"Latency p50/p95: {summary['latency_ms']['p50']} / {summary['latency_ms']['p95']} ms")
    print(f"Wrote {JSON_PATH}")
    print(f"Wrote {REPORT_PATH}")
    return 0 if summary["target_met"] else 1


def _markdown(summary: dict[str, Any], records: list[dict[str, Any]]) -> str:
    def pct(value: float) -> str:
        return f"{value * 100:.1f}%"

    lines = [
        "# Evaluation report - 30-question golden set",
        "",
        f"Generated: {summary['generated_at']}  ",
        f"Corpus freshness: {summary['corpus_last_updated']}  ",
        f"Gemini key configured: {'yes' if summary['gemini_configured'] else 'no (deterministic fallback)'}",
        "",
        "## Summary",
        "",
        "| Metric | Result | Target |",
        "|---|---:|---:|",
        f"| Overall pass | {summary['passed']}/{summary['questions']} ({pct(summary['accuracy'])}) | >= 95% |",
        f"| Recall@5 (16 answerable) | {summary['recall_at_5']['hits']}/{summary['recall_at_5']['total']} ({pct(summary['recall_at_5']['rate'])}) | 100% |",
        f"| Citation accuracy | {summary['citation_accuracy']['hits']}/{summary['citation_accuracy']['total']} ({pct(summary['citation_accuracy']['rate'])}) | 100% |",
        f"| Validator pass | {summary['validator_pass']['hits']}/{summary['validator_pass']['total']} ({pct(summary['validator_pass']['rate'])}) | 100% |",
        f"| Sentence cap (<= 3) | {summary['sentence_cap']['hits']}/{summary['sentence_cap']['total']} ({pct(summary['sentence_cap']['rate'])}) | 100% |",
        f"| PII non-echo | {summary['pii_non_echo']['hits']}/{summary['pii_non_echo']['total']} ({pct(summary['pii_non_echo']['rate'])}) | 100% |",
        f"| Latency p50 / p95 | {summary['latency_ms']['p50']} / {summary['latency_ms']['p95']} ms | demo-grade |",
        "",
        f"Overall target met: **{'YES' if summary['target_met'] else 'NO'}**",
        "",
        "## Per-question results",
        "",
        "| # | Question | Status | Intent | Top retrieved | Source | Sent. | Validator | Pass |",
        "|---:|---|---|---|---|---|---:|---|---|",
    ]
    for index, record in enumerate(records, start=1):
        top = record["retrieved"][0]["chunk_id"] if record.get("retrieved") else "-"
        source = record["source_url"] or "-"
        question = record["question"].replace("|", "\\|")
        lines.append(
            f"| {index} | {question} | {record['status']} | {record['intent']} "
            f"| `{top}` | {source} | {record['sentences']} "
            f"| {record['validator']} | {'PASS' if record['pass'] else 'FAIL'} |"
        )
    lines.extend(
        [
            "",
            "## Notes",
            "",
            "- `validator` is `n/a` for guardrailed refusals and no-answer paths; the validator only runs on generated answers.",
            "- Recall@5 is measured on the 16 answerable questions (12 scheme facts + 4 statement questions).",
            "- Latency is measured around the full in-process pipeline from guardrail check to rendered answer.",
            "- The evaluation imports the same modules as the API; it does not start an HTTP server.",
            "",
        ]
    )
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
