"""Phase 2 - loading: snapshot six allowlisted pages and normalize facts.

Network access happens only in this module and only from the build CLI. The
FastAPI runtime never imports a fetch function.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from bs4 import BeautifulSoup

from apps.api.config import (
    CORE_FACTS,
    DOCUMENTS_MANIFEST_PATH,
    DOCUMENTS_PATH,
    RAW_DIR,
    SourceSpec,
)

EXTRACTOR_VERSION = "load-v1"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
)
STATEMENT_HEADINGS = (
    "Introduction",
    "What is a Capital Gain Statement?",
    "Why is it Important?",
    "How to Get Capital Gain Statement for Mutual Fund schemes",
    "1. From Registrar & Transfer Agents (RTAs)",
    "2. From Mutual Fund Distributor Platforms",
    "3. From AMC (Asset Management Company) Websites",
    "4. Via CAS (Consolidated Account Statement)",
    "Points to Remember",
    "Conclusion",
)

PERFORMANCE_TOKENS = (
    "cagr",
    "xirr",
    "annualised return",
    "annualized return",
    "category average",
    "fund return",
    "nav",
    "rating",
    "rank within category",
)
CONTACT_RE = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.]+|(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"
)


class LoadError(RuntimeError):
    """Raised when a source cannot be fetched or a core fact cannot be parsed."""


@dataclass(slots=True)
class FetchResult:
    spec: SourceSpec
    final_url: str
    http_status: int
    fetched_at: str
    body: bytes
    transport: str


# ---------------------------------------------------------------------------
# Fetching and snapshots
# ---------------------------------------------------------------------------


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_timestamp(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def file_timestamp(moment: datetime) -> str:
    # Windows forbids ':' in filenames.
    return moment.strftime("%Y-%m-%dT%H-%M-%SZ")


def sha256_bytes(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def fetch_http(spec: SourceSpec, *, client: httpx.Client | None = None) -> FetchResult:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept-Language": "en-IN,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml",
    }
    own_client = client is None
    http = client or httpx.Client(
        headers=headers, follow_redirects=True, timeout=20.0
    )
    try:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = http.get(spec.source_url)
                if response.status_code == 200:
                    return FetchResult(
                        spec=spec,
                        final_url=str(response.url),
                        http_status=response.status_code,
                        fetched_at=iso_timestamp(utc_now()),
                        body=response.content,
                        transport="http",
                    )
                last_error = LoadError(
                    f"{spec.doc_id}: HTTP {response.status_code}"
                )
            except httpx.HTTPError as error:  # pragma: no cover - network path
                last_error = error
            if attempt < 2:
                time.sleep(2**attempt)
        raise LoadError(f"{spec.doc_id}: fetch failed ({last_error})")
    finally:
        if own_client:
            http.close()


def fetch_browser(spec: SourceSpec) -> FetchResult:
    """Fetch S6 with Playwright Chromium; the site rejects plain HTTP."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:  # pragma: no cover - install-time guard
        raise LoadError("Playwright is not installed") from error

    try:
        with sync_playwright() as playwright:
            browser = None
            last_error: Exception | None = None
            for launch_args in (
                {"headless": True, "channel": "chrome"},
                {"headless": True},
            ):
                try:
                    browser = playwright.chromium.launch(**launch_args)
                    break
                except Exception as error:  # pragma: no cover - local fallback
                    last_error = error
            if browser is None:
                raise LoadError(f"no Chromium available ({last_error})")
            page = browser.new_page(
                viewport={"width": 1440, "height": 900},
                user_agent=USER_AGENT,
                locale="en-IN",
            )
            response = page.goto(spec.source_url, wait_until="domcontentloaded")
            page.wait_for_selector("h1", timeout=20_000)
            page.wait_for_timeout(1_500)
            body = page.content().encode("utf-8")
            final_url = page.url
            status = response.status if response else 200
            browser.close()
    except Exception as error:  # pragma: no cover - network path
        raise LoadError(f"{spec.doc_id}: browser fetch failed ({error})") from error

    if status != 200:
        raise LoadError(f"{spec.doc_id}: HTTP {status}")
    return FetchResult(
        spec=spec,
        final_url=final_url,
        http_status=status,
        fetched_at=iso_timestamp(utc_now()),
        body=body,
        transport="browser",
    )


def snapshot_dir(doc_id: str) -> Path:
    return RAW_DIR / doc_id


def write_snapshot(result: FetchResult) -> tuple[Path, Path]:
    """Write raw bytes and a sidecar before any parsing happens."""
    moment = datetime.strptime(result.fetched_at, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc
    )
    directory = snapshot_dir(result.spec.doc_id)
    directory.mkdir(parents=True, exist_ok=True)
    stem = file_timestamp(moment)
    html_path = directory / f"{stem}.html"
    sidecar_path = directory / f"{stem}.json"
    html_path.write_bytes(result.body)
    sidecar = {
        "url": result.spec.source_url,
        "final_url": result.final_url,
        "http_status": result.http_status,
        "fetched_at": result.fetched_at,
        "sha256": sha256_bytes(result.body),
        "bytes": len(result.body),
        "transport": result.transport,
        "user_agent": USER_AGENT,
        "extractor_version": EXTRACTOR_VERSION,
    }
    sidecar_path.write_text(
        json.dumps(sidecar, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return html_path, sidecar_path


def newest_snapshot(doc_id: str) -> tuple[Path, dict[str, Any]]:
    directory = snapshot_dir(doc_id)
    sidecars = sorted(directory.glob("*.json"))
    if not sidecars:
        raise LoadError(f"{doc_id}: no snapshot found; run --refresh first")
    sidecar_path = sidecars[-1]
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    html_path = sidecar_path.with_suffix(".html")
    if not html_path.exists():
        raise LoadError(f"{doc_id}: sidecar without HTML body")
    if sha256_bytes(html_path.read_bytes()) != sidecar.get("sha256"):
        raise LoadError(f"{doc_id}: snapshot hash mismatch")
    return html_path, sidecar


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    text = re.sub(r"\s+", " ", value).strip()
    return text or None


def visible_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    return clean_text(soup.get_text(" ")) or ""


def next_data(html: str) -> dict[str, Any] | None:
    soup = BeautifulSoup(html, "lxml")
    node = soup.find("script", id="__NEXT_DATA__")
    if not node or not node.string:
        return None
    try:
        return json.loads(node.string)
    except json.JSONDecodeError:
        return None


def indian_number(value: float, decimals: int = 2) -> str:
    """Format with Indian digit grouping without locale dependencies."""
    formatted = f"{value:,.{decimals}f}"
    if decimals:
        whole, fraction = formatted.split(".")
    else:
        whole, fraction = formatted, ""
    digits = whole.replace(",", "")
    if len(digits) <= 3:
        grouped = digits
    else:
        head, tail = digits[:-3], digits[-3:]
        parts: list[str] = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        grouped = ",".join(parts + [tail])
    return f"{grouped}.{fraction}" if decimals else grouped


def inr(value: float, suffix: str = "") -> str:
    decimals = 2 if suffix else 0
    return f"₹{indian_number(value, decimals)}{suffix}"


def title_risk(value: str) -> str:
    words = [word.capitalize() for word in value.split()]
    return " ".join(words) + " Risk"


def normalize_exit_load(value: str | None) -> str | None:
    text = clean_text(value)
    if not text:
        return None
    text = re.sub(r"^exit load(?: of)?\s*", "", text, flags=re.I)
    text = text.strip(" .;")
    if text.lower() in {"nil", "none", "zero", "na", "n/a"}:
        return "Nil"
    return text or None


def format_lock_in(lock_in: dict[str, Any] | None) -> str | None:
    if not lock_in:
        return None
    years = int(lock_in.get("years") or 0)
    months = int(lock_in.get("months") or 0)
    days = int(lock_in.get("days") or 0)
    parts: list[str] = []
    if years:
        parts.append(f"{years} year" + ("" if years == 1 else "s"))
    if months:
        parts.append(f"{months} month" + ("" if months == 1 else "s"))
    if days:
        parts.append(f"{days} day" + ("" if days == 1 else "s"))
    return " ".join(parts) or None


def _launch_date_from_text(text: str, fallback: str | None) -> str | None:
    match = re.search(
        r"made available to investors on (\d{1,2} [A-Z][a-z]{2} \d{4})", text
    )
    if not match:
        match = re.search(
            r"Launch Date\s*(\d{1,2} [A-Z][a-z]{2} \d{4})", text
        )
    if match:
        return match.group(1)
    if fallback:
        for pattern in ("%d-%b-%Y", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(fallback, pattern).strftime("%d %b %Y")
            except ValueError:
                continue
    return None


def _risk_from_text(text: str, scheme_name: str | None = None) -> str | None:
    patterns = []
    if scheme_name:
        patterns.append(
            rf"{re.escape(scheme_name)}\s+is rated\s+([A-Za-z ]+?)\s+risk"
        )
    patterns.append(r"is rated\s+([A-Za-z ]+?)\s+risk")
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.I)
        if match:
            return title_risk(match.group(1).strip())
    return None


def _plain_html(fragment: str) -> str:
    soup = BeautifulSoup(fragment, "lxml")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return clean_text(soup.get_text(" ")) or ""


def _strip_links(text: str) -> str:
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"www\.\S+", "", text)
    return clean_text(text) or ""


def _has_contact(text: str) -> bool:
    return bool(CONTACT_RE.search(text))


def _has_performance_keyword(text: str) -> bool:
    lowered = text.lower()
    return any(token in lowered for token in PERFORMANCE_TOKENS)


def _sanitize_amc_about(text: str) -> str:
    """Drop ranking/profit claims; keep only neutral AMC facts."""
    banned = ("largest", "most profitable", "rank", "award", "return", "rating")
    sentences = re.split(r"(?<=[.!?])\s+", text)
    kept = [
        sentence
        for sentence in sentences
        if sentence and not any(word in sentence.lower() for word in banned)
    ]
    return " ".join(kept).strip()


# ---------------------------------------------------------------------------
# Extraction
# ---------------------------------------------------------------------------


def _scheme_from_next_data(
    spec: SourceSpec, data: dict[str, Any], text: str
) -> dict[str, Any]:
    payload = data["props"]["pageProps"].get("mfServerSideData")
    if not isinstance(payload, dict):
        raise LoadError(f"{spec.doc_id}: mfServerSideData missing")

    name = clean_text(payload.get("scheme_name")) or spec.scheme_name
    category = " – ".join(
        part
        for part in (
            clean_text(payload.get("category")),
            clean_text(payload.get("sub_category")),
        )
        if part
    )
    managers = [
        clean_text(person.get("person_name"))
        for person in payload.get("fund_manager_details") or []
    ]
    managers = [manager for manager in managers if manager]
    launch_date = _launch_date_from_text(text, payload.get("launch_date"))
    expense = clean_text(payload.get("expense_ratio"))
    min_sip = payload.get("min_sip_investment")
    min_lumpsum = payload.get("min_investment_amount")
    aum = payload.get("aum")
    lock_in_value = format_lock_in(payload.get("lock_in"))

    facts = {
        "expense_ratio": f"{expense}%" if expense else None,
        "min_sip": inr(float(min_sip)) if min_sip is not None else None,
        "min_lumpsum": (
            inr(float(min_lumpsum)) if min_lumpsum is not None else None
        ),
        "exit_load": normalize_exit_load(payload.get("exit_load")),
        "lock_in": lock_in_value,
        "risk": _risk_from_text(text, name),
        "benchmark": clean_text(payload.get("benchmark_name"))
        or clean_text(payload.get("benchmark")),
        "category": category or None,
        "fund_house": clean_text(payload.get("fund_house")),
        "aum": inr(float(aum), " Cr") if aum is not None else None,
        "launch_date": launch_date,
        "fund_manager": ", ".join(managers) or None,
        "objective": clean_text(payload.get("description")),
    }

    derived: list[str] = []
    if spec.scheme_id != "hdfc-elss":
        if lock_in_value:
            raise LoadError(
                f"{spec.doc_id}: unexpected lock-in for a non-ELSS scheme"
            )
        facts["lock_in"] = "Not applicable"
        derived.append("lock_in")

    if not facts["risk"]:
        facts["risk"] = _risk_from_text(text)
    if not facts["launch_date"]:
        facts["launch_date"] = _launch_date_from_text(text, None)

    return {
        "facts": facts,
        "derived_attributes": derived,
        "sections": _scheme_sections(spec, facts),
    }


def _scheme_sections(spec: SourceSpec, facts: dict[str, Any]) -> list[dict[str, str]]:
    name = spec.scheme_name
    sub_category = (facts.get("category") or "").split(" – ")[-1]
    about_parts = [
        f"{name} is a mutual fund scheme in the {sub_category} category, "
        "managed by HDFC Mutual Fund."
    ]
    if facts.get("launch_date"):
        about_parts.append(
            f"This scheme was made available to investors on {facts['launch_date']}."
        )
    if facts.get("fund_manager"):
        about_parts.append(
            f"The current fund manager is {facts['fund_manager']}."
        )
    if facts.get("aum"):
        about_parts.append(f"The scheme's assets under management are {facts['aum']}.")
    sections = [
        {"heading": "About the scheme", "text": " ".join(about_parts)},
    ]
    if facts.get("objective"):
        sections.append(
            {"heading": "Investment objective", "text": facts["objective"]}
        )
    if facts.get("fund_manager"):
        sections.append(
            {
                "heading": "Fund manager",
                "text": (
                    f"{name} is managed by {facts['fund_manager']}. "
                    "Only the manager names are recorded; biographies are out of scope."
                ),
            }
        )
    return sections


def _scheme_from_visible_text(spec: SourceSpec, text: str) -> dict[str, Any]:
    name = spec.source_title
    expense = re.search(r"Expense ratio\s*([0-9]+(?:\.[0-9]+)?%)", text)
    min_sip = re.search(r"Minimum SIP Investment is set to ₹([0-9,]+)", text)
    min_lumpsum = re.search(r"Minimum Lumpsum Investment is ₹([0-9,]+)", text)
    exit_load = re.search(r"Exit load of ([^.;\n]+)", text)
    benchmark = re.search(
        r"Fund benchmark\s*([A-Za-z0-9 .]+?)\s*(?:Rank|Total AUM|Date)", text
    )
    aum = re.search(
        r"Asset Under Management\(AUM\) of ₹([0-9,.]+) Cr", text
    )
    category = re.search(r"is a ([A-Za-z ]+) Mutual Fund Scheme", text)
    fund_house = re.search(r"launched by ([A-Za-z ]+)\.", text)
    manager = re.search(
        r"([A-Z][a-z]+(?: [A-Z][a-z]+)+) is the Current Fund Manager", text
    )
    objective = re.search(
        r";\s*(The scheme seeks.*?)(?: Fund benchmark|\n)", text
    )
    lock = re.search(r"lock[- ]?in[^.]*?(\d+)\s+years?", text, flags=re.I)
    facts = {
        "expense_ratio": expense.group(1) if expense else None,
        "min_sip": f"₹{min_sip.group(1)}" if min_sip else None,
        "min_lumpsum": f"₹{min_lumpsum.group(1)}" if min_lumpsum else None,
        "exit_load": normalize_exit_load(exit_load.group(1) if exit_load else None),
        "lock_in": f"{lock.group(1)} years" if lock else None,
        "risk": _risk_from_text(text, name),
        "benchmark": clean_text(benchmark.group(1)) if benchmark else None,
        "category": clean_text(category.group(1)) if category else None,
        "fund_house": clean_text(fund_house.group(1)) if fund_house else None,
        "aum": f"₹{aum.group(1)} Cr" if aum else None,
        "launch_date": _launch_date_from_text(text, None),
        "fund_manager": manager.group(1) if manager else None,
        "objective": clean_text(objective.group(1)) if objective else None,
    }
    derived: list[str] = []
    if spec.scheme_id != "hdfc-elss" and not facts["lock_in"]:
        facts["lock_in"] = "Not applicable"
        derived.append("lock_in")
    return {
        "facts": facts,
        "derived_attributes": derived,
        "sections": _scheme_sections(spec, facts),
    }


def _extract_amc(spec: SourceSpec, html: str) -> dict[str, Any]:
    data = next_data(html)
    if data:
        items = data.get("props", {}).get("pageProps", {}).get("amcMainPageData")
        if not isinstance(items, list) or len(items) < 2:
            raise LoadError(f"{spec.doc_id}: AMC payload missing")
        info = items[1].get("key_information") or {}
        total_aum = info.get("total_aum")
        incorporation = clean_text(info.get("amc_incorporation_date"))
        launch_date = None
        if incorporation:
            try:
                launch_date = datetime.strptime(
                    incorporation[:10], "%Y-%m-%d"
                ).strftime("%d %b %Y")
            except ValueError:
                launch_date = None
        about = ""
        for item in items[1].get("contentList") or []:
            if item.get("title") == "HDFC Mutual Fund":
                about = _plain_html(item.get("content") or "")
                break
        about = _sanitize_amc_about(about)
        facts = {
            "fund_house": clean_text(info.get("fund_house")) or "HDFC Mutual Fund",
            "aum": inr(float(total_aum), " Cr") if total_aum else None,
            "launch_date": launch_date,
            "category": "Asset management company",
        }
        sections = []
        if about:
            sections.append({"heading": "HDFC Mutual Fund", "text": about})
        detail_parts = ["HDFC Mutual Fund is an asset management company in India."]
        if facts["aum"]:
            detail_parts.append(f"Its total assets under management are {facts['aum']}.")
        if launch_date:
            detail_parts.append(f"It was incorporated on {launch_date}.")
        sections.append(
            {"heading": "AMC overview", "text": " ".join(detail_parts)}
        )
        return {"facts": facts, "derived_attributes": [], "sections": sections}

    text = visible_text(html)
    aum_match = re.search(r"AUM ₹([0-9,.]+)Cr", text)
    funcmatch = re.search(r"(HDFC Mutual Fund)", text)
    return {
        "facts": {
            "fund_house": funcmatch.group(1) if funcmatch else "HDFC Mutual Fund",
            "aum": f"₹{aum_match.group(1)} Cr" if aum_match else None,
            "launch_date": _launch_date_from_text(text, None),
            "category": "Asset management company",
        },
        "derived_attributes": [],
        "sections": [
            {
                "heading": "AMC overview",
                "text": clean_text(text[:1200]) or "HDFC Mutual Fund.",
            }
        ],
    }


def _statement_sections(html: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(
        ["script", "style", "noscript", "svg", "nav", "footer", "header", "form"]
    ):
        tag.decompose()
    heading = soup.find(
        "h1", string=lambda value: value and "capital gain statement" in value.lower()
    )
    if not heading:
        raise LoadError("s6-hdfc-statement: article heading missing")

    allowed = {name.lower() for name in STATEMENT_HEADINGS}
    sections: list[dict[str, str]] = []
    current: dict[str, Any] | None = None

    def flush() -> None:
        nonlocal current
        if current and current["parts"]:
            sections.append(
                {
                    "heading": current["heading"],
                    "text": " ".join(current["parts"]),
                }
            )
        current = None

    for node in heading.find_all_next(["h2", "h3", "p", "li"]):
        text = clean_text(node.get_text(" ", strip=True)) or ""
        if node.name in {"h2", "h3"}:
            if node.name == "h2" and (
                text.lower().startswith("faqs")
                or text.lower().startswith("did you find this interesting")
            ):
                break
            if node.name == "h2":
                flush()
                if text.lower() in allowed:
                    current = {"heading": text, "parts": []}
            continue
        if current is None or not text:
            continue
        if node.name == "p" and node.find_parent("li"):
            continue
        text = _strip_links(text)
        text = re.sub(r"\(\s*\)", "", text)
        text = clean_text(text) or ""
        if not text or _has_contact(text):
            continue
        if node.name == "li" and not text.endswith((".", "!", "?")):
            text += "."
        current["parts"].append(text)
    flush()
    return sections


def _extract_statement(spec: SourceSpec, html: str) -> dict[str, Any]:
    sections = _statement_sections(html)
    if not sections:
        raise LoadError(f"{spec.doc_id}: no statement sections extracted")
    return {"facts": {}, "derived_attributes": [], "sections": sections}


def extract_document(
    spec: SourceSpec, body: bytes, fetched_at: str, sha256: str
) -> dict[str, Any]:
    html = body.decode("utf-8", errors="replace")
    if spec.doc_type == "statement":
        extracted = _extract_statement(spec, html)
    elif spec.doc_type == "amc":
        extracted = _extract_amc(spec, html)
    else:
        text = visible_text(html)
        data = next_data(html)
        if data:
            extracted = _scheme_from_next_data(spec, data, text)
        else:
            extracted = _scheme_from_visible_text(spec, text)

    facts = {
        key: clean_text(value) if value is not None else None
        for key, value in extracted["facts"].items()
    }
    if spec.doc_type == "scheme":
        missing_core = [key for key in CORE_FACTS if not facts.get(key)]
        if len(missing_core) > 2:
            raise LoadError(
                f"{spec.doc_id}: too many missing core facts: {missing_core}"
            )

    sections = extracted["sections"]
    char_count = sum(len(section["text"]) for section in sections)
    if char_count < 300:
        raise LoadError(
            f"{spec.doc_id}: extracted body text too short ({char_count} chars)"
        )

    return {
        "doc_id": spec.doc_id,
        "scheme_id": spec.scheme_id if spec.doc_type != "statement" else None,
        "scheme_name": spec.scheme_name,
        "amc": spec.amc,
        "doc_type": spec.doc_type,
        "source_url": spec.source_url,
        "source_title": spec.source_title,
        "fetched_at": fetched_at,
        "content_sha256": sha256,
        "facts": facts,
        "derived_attributes": extracted["derived_attributes"],
        "sections": sections,
    }


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def load_documents(
    sources: tuple[SourceSpec, ...],
    *,
    refresh: bool = True,
    fetcher_http=fetch_http,
    fetcher_browser=fetch_browser,
) -> list[dict[str, Any]]:
    documents: list[dict[str, Any]] = []
    for spec in sources:
        if refresh:
            result = (
                fetcher_browser(spec)
                if spec.transport == "browser"
                else fetcher_http(spec)
            )
            html_path, sidecar_path = write_snapshot(result)
            sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
        else:
            html_path, sidecar = newest_snapshot(spec.doc_id)
        documents.append(
            extract_document(
                spec,
                html_path.read_bytes(),
                sidecar["fetched_at"],
                sidecar["sha256"],
            )
        )
    documents.sort(key=lambda doc: doc["doc_id"])
    return documents


def write_documents(
    documents: list[dict[str, Any]],
    manifest_documents: list[dict[str, Any]] | None = None,
) -> None:
    DOCUMENTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        json.dumps(document, ensure_ascii=False, sort_keys=True) for document in documents
    ]
    DOCUMENTS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    manifest = {
        "built_at": iso_timestamp(utc_now()),
        "extractor_version": EXTRACTOR_VERSION,
        "allowed_urls": [document["source_url"] for document in documents],
        "documents": manifest_documents or [],
    }
    DOCUMENTS_MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def build_manifest_entries(
    documents: list[dict[str, Any]], snapshots: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    entries = []
    for document in documents:
        sidecar = snapshots[document["doc_id"]]
        entries.append(
            {
                "doc_id": document["doc_id"],
                "doc_type": document["doc_type"],
                "source_title": document["source_title"],
                "url": document["source_url"],
                "final_url": sidecar.get("final_url", document["source_url"]),
                "http_status": sidecar.get("http_status", 200),
                "fetched_at": document["fetched_at"],
                "sha256": document["content_sha256"],
                "bytes": sidecar.get("bytes", 0),
                "char_count": sum(
                    len(section["text"]) for section in document["sections"]
                ),
                "sections_found": len(document["sections"]),
                "facts_found": sum(
                    1 for value in document["facts"].values() if value
                ),
                "status": "ok",
            }
        )
    return entries
