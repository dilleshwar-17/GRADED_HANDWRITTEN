#!/usr/bin/env python
"""Debug: what does the Streamlit page show right now?"""

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, channel="msedge")
    page = browser.new_page(viewport={"width": 1500, "height": 950})
    page.goto("http://localhost:8502", wait_until="networkidle", timeout=60_000)
    page.wait_for_timeout(6000)
    page.screenshot(path="reports/screenshots/debug_page.png", full_page=True)

    print("=== VISIBLE TEXT (first 3000 chars) ===")
    print(page.inner_text("body")[:3000])

    print()
    print("=== INPUT COUNTS ===")
    for sel in ['input[type="text"]', 'input[type="file"]', '[data-testid="stTextInput"]',
                '[data-testid="stFileUploader"]', 'button']:
        print(f"  {sel}: {page.locator(sel).count()}")

    browser.close()
