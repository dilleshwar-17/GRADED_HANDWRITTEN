#!/usr/bin/env python
"""Browser automation review of the teacher UI using Playwright.

Walks the 8-step wizard, verifies each step renders, and saves screenshots
to reports/screenshots/. Read-only - no submissions are triggered here.
"""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8502"
SHOTS = Path("reports") / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

STEPS = [
    "1 · Examination",
    "2 · Student Scripts",
    "3 · Process",
    "4 · Compare",
    "5 · Final Output & Scoring",
    "6 · Excel Sheet",
    "7 · Visualization",
    "8 · Publish",
]

review = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, channel="msedge")
    page = browser.new_page(viewport={"width": 1500, "height": 950})
    page.goto(URL, wait_until="networkidle", timeout=60_000)

    # App title
    page.wait_for_selector("text=Handwritten Answer-Sheet Evaluation", timeout=60_000)
    review.append(("app title", "PASS"))
    page.screenshot(path=str(SHOTS / "00_home.png"), full_page=True)

    for index, step in enumerate(STEPS, start=1):
        label = page.get_by_text(step, exact=True).first
        label.click()
        page.wait_for_timeout(2500)  # streamlit re-render
        shot = SHOTS / f"{index:02d}_{step.split(chr(183))[0].strip().replace(' ', '_')}.png"
        page.screenshot(path=str(shot), full_page=True)
        review.append((step, f"clicked, screenshot {shot.name}"))

    # Verify step-specific content
    page.get_by_text("1 · Examination", exact=True).first.click()
    page.wait_for_timeout(2000)
    has_name_field = page.get_by_text("Examination name *").count() > 0
    has_key_uploader = page.get_by_text("Answer key (CSV / TXT)").count() > 0
    review.append(("examination name field present", "PASS" if has_name_field else "FAIL"))
    review.append(("answer key uploader present", "PASS" if has_key_uploader else "FAIL"))

    page.get_by_text("2 · Student Scripts", exact=True).first.click()
    page.wait_for_timeout(2000)
    has_uploader = page.get_by_text("Student answer scripts").count() > 0
    review.append(("student scripts uploader present", "PASS" if has_uploader else "FAIL"))

    browser.close()

print(f"URL reviewed: {URL}")
for item, status in review:
    print(f"  [{status}] {item}")
print(f"\nScreenshots saved to {SHOTS}")
