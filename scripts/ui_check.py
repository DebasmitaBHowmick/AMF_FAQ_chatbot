"""UI gate check at 360x640, 768x1024 and 1440x900.

Requires the web dev server on http://127.0.0.1:3000. Uses the locally
installed Chrome channel (same transport used for the S6 build fetch).

Usage:
    apps/api/.venv/Scripts/python.exe scripts/ui_check.py
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "screenshots"
REPORT = ROOT / "docs" / "phase-reports" / "ui-check.json"
BASE_URL = "http://127.0.0.1:3000"
KEY = "indmoney.mf.facts.history.v1"

now = int(time.time() * 1000)
HISTORY = [
    {
        "id": "conv_demo_1",
        "title": "Expense ratio of HDFC Flexi Cap",
        "createdAt": now - 5 * 60 * 1000,
        "updatedAt": now - 2 * 60 * 1000,
        "messages": [
            {
                "id": "msg_demo_1",
                "role": "user",
                "answer": "What is the expense ratio of HDFC Flexi Cap Fund?",
                "status": "answered",
                "source": None,
                "lastUpdated": None,
                "intent": "unknown",
            },
            {
                "id": "msg_demo_2",
                "role": "assistant",
                "answer": "HDFC Flexi Cap Fund - Direct Plan Growth's expense ratio is 0.74%.",
                "status": "answered",
                "source": {
                    "title": "HDFC Flexi Cap Direct Plan Growth",
                    "url": "https://groww.in/mutual-funds/hdfc-equity-fund-direct-growth",
                },
                "lastUpdated": "2026-12-04",
                "intent": "scheme_fact",
            },
        ],
    },
    {
        "id": "conv_demo_2",
        "title": "ELSS lock-in period",
        "createdAt": now - 27 * 60 * 60 * 1000,
        "updatedAt": now - 26 * 60 * 60 * 1000,
        "messages": [
            {
                "id": "msg_demo_3",
                "role": "user",
                "answer": "What is the lock-in period for HDFC ELSS Tax Saver?",
                "status": "answered",
                "source": None,
                "lastUpdated": None,
                "intent": "unknown",
            },
            {
                "id": "msg_demo_4",
                "role": "assistant",
                "answer": "The lock-in for HDFC ELSS Tax Saver Fund - Direct Plan Growth is 3 years.",
                "status": "answered",
                "source": {
                    "title": "HDFC ELSS Tax Saver Fund Direct Plan Growth",
                    "url": "https://groww.in/mutual-funds/hdfc-elss-tax-saver-fund-direct-plan-growth",
                },
                "lastUpdated": "2026-12-04",
                "intent": "scheme_fact",
            },
        ],
    },
]

INIT_SCRIPT = f"""
try {{
  localStorage.setItem(
    {json.dumps(KEY)},
    JSON.stringify({json.dumps(HISTORY)})
  );
}} catch (error) {{}}
"""

MEASURE = """
() => {
  const visible = (el) => {
    const rect = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    return rect.width > 0 && rect.height > 0 &&
      style.visibility !== 'hidden' && style.display !== 'none';
  };
  const rectOf = (el) => {
    const rect = el.getBoundingClientRect();
    return {
      w: Math.round(rect.width),
      h: Math.round(rect.height),
      top: Math.round(rect.top),
      bottom: Math.round(rect.bottom),
    };
  };
  const aside = [...document.querySelectorAll('aside')]
    .find((el) => el.offsetParent !== null);
  const menu = document.querySelector('[aria-label="Open conversation history"]');
  const nav = document.querySelector('nav[aria-label="Conversation history"]');
  const composer = document.querySelector('#composer');
  const form = composer ? composer.closest('form') : null;
  const main = document.querySelector('main');
  const smallTargets = [...document.querySelectorAll('button, a[href], textarea')]
    .filter(visible)
    .map((el) => ({
      label: (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 50),
      ...rectOf(el),
    }))
    .filter((item) => item.w < 44 || item.h < 44);
  return {
    vw: window.innerWidth,
    vh: window.innerHeight,
    docW: document.documentElement.scrollWidth,
    overflowX: document.documentElement.scrollWidth > window.innerWidth,
    mainOverflowX: Boolean(main && main.scrollWidth > main.clientWidth + 1),
    composerFontPx: composer
      ? parseFloat(getComputedStyle(composer).fontSize)
      : null,
    sidebarVisible: Boolean(aside && aside.getAttribute('role') !== 'dialog'),
    menuVisible: Boolean(menu && visible(menu)),
    navVisible: Boolean(nav && visible(nav)),
    navText: nav ? nav.innerText : null,
    composerVisible: Boolean(composer && visible(composer)),
    composerFormBottom: form ? Math.round(form.getBoundingClientRect().bottom) : null,
    messageBlocks: document.querySelectorAll('[role="log"] > *').length,
    sourceLinks: [...document.querySelectorAll('a[href^="http"]')]
      .filter(visible)
      .map((a) => a.href),
    smallTargets,
  };
}
"""


def check_viewport(page: Page, width: int, height: int) -> dict:
    page.set_viewport_size({"width": width, "height": height})
    page.goto(BASE_URL, wait_until="networkidle")
    page.wait_for_selector("#composer", state="visible")
    page.wait_for_timeout(400)

    welcome = page.evaluate(MEASURE)
    page.screenshot(path=str(SHOTS / f"ui-{width}-welcome.png"))

    # Mobile/tablet: open the drawer and capture it.
    if width < 1024:
        page.get_by_role("button", name="Open conversation history").click()
        page.wait_for_selector('aside[role="dialog"]', state="visible")
        drawer = page.evaluate(MEASURE)
        page.screenshot(path=str(SHOTS / f"ui-{width}-drawer.png"))
        page.keyboard.press("Escape")
        page.wait_for_selector('aside[role="dialog"]', state="hidden")
        drawer["closedWithEscape"] = True
    else:
        drawer = None
        page.screenshot(path=str(SHOTS / f"ui-{width}-sidebar.png"))

    # Open the older conversation from history.
    if width < 1024:
        page.get_by_role("button", name="Open conversation history").click()
    nav = page.get_by_role("navigation", name="Conversation history")
    nav.get_by_role("button").filter(has_text="Expense ratio of HDFC Flexi Cap").click()
    page.wait_for_selector('[role="log"]', state="visible")
    page.wait_for_timeout(300)
    chat = page.evaluate(MEASURE)
    chat["hasFreshness"] = page.get_by_text("Last updated from sources").is_visible()
    page.screenshot(path=str(SHOTS / f"ui-{width}-chat.png"))

    return {
        "viewport": f"{width}x{height}",
        "welcome": welcome,
        "drawer": drawer,
        "chat": chat,
    }


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    results = []
    console_errors: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        for width, height in (
            (320, 568),
            (360, 640),
            (390, 844),
            (412, 915),
            (640, 360),
            (768, 1024),
            (1440, 900),
        ):
            context = browser.new_context(viewport={"width": width, "height": height})
            context.add_init_script(INIT_SCRIPT)
            page = context.new_page()
            page.on(
                "console",
                lambda message: console_errors.append(message.text)
                if message.type == "error"
                else None,
            )
            page.on("pageerror", lambda error: console_errors.append(str(error)))
            results.append(check_viewport(page, width, height))
            context.close()
        browser.close()

    payload = {
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "base_url": BASE_URL,
        "viewports": results,
        "console_errors": console_errors,
    }
    REPORT.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    ok = True
    for result in results:
        welcome = result["welcome"]
        chat = result["chat"]
        checks = {
            "no horizontal overflow": not welcome["overflowX"]
            and not chat["overflowX"]
            and not welcome["mainOverflowX"]
            and not chat["mainOverflowX"],
            "composer font >= 16px (no iOS zoom)": (
                (welcome["composerFontPx"] or 0) >= 16
            ),
            "composer within viewport": (
                welcome["composerFormBottom"] is not None
                and welcome["composerFormBottom"] <= welcome["vh"] + 1
            ),
            "sidebar desktop / menu mobile": (
                welcome["sidebarVisible"] if welcome["vw"] >= 1024
                else welcome["menuVisible"]
            ),
            "history rendered": "Expense ratio of HDFC Flexi Cap"
            in (welcome["navText"] or ""),
            "conversation opens": chat["messageBlocks"] >= 2,
            "source and freshness render": bool(chat["sourceLinks"])
            and chat["hasFreshness"],
            "tap targets >= 44px": not welcome["smallTargets"]
            and not chat["smallTargets"],
        }
        if welcome["vw"] < 1024:
            checks["drawer closes with Escape"] = bool(
                result["drawer"] and result["drawer"].get("closedWithEscape")
            )
        print(f"\n{result['viewport']}")
        for label, passed in checks.items():
            print(f"  {'PASS' if passed else 'FAIL'}  {label}")
            ok = ok and passed

    if console_errors:
        print("\nConsole errors:")
        for error in console_errors:
            print(f"  {error}")
        ok = False

    print(f"\nWrote {REPORT}")
    print(f"Wrote screenshots to {SHOTS}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
