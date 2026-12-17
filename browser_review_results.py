#!/usr/bin/env python
"""Second browser pass - verify the UI shows real processed results.

Requires that at least one script was processed in this Streamlit session.
"""

from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8502"
SHOTS = Path("reports") / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

review = []

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, channel="msedge")
    page = browser.new_page(viewport={"width": 1500, "height": 950})
    page.goto(URL, wait_until="networkidle", timeout=60_000)
    page.wait_for_selector("text=Handwritten Answer-Sheet Evaluation", timeout=60_000)

    # Step 4 - Compare
    page.get_by_text("4 · Compare", exact=True).first.click()
    page.wait_for_timeout(3000)
    page.screenshot(path=str(SHOTS / "10_compare.png"), full_page=True)
    has_tesseract = page.get_by_text("A · Tesseract OCR").count() > 0
    has_docmodel = page.get_by_text("B · Document model").count() > 0
    has_vision = page.get_by_text("C · Vision AI (text)").count() > 0
    review.append(("compare shows A · Tesseract", "PASS" if has_tesseract else "FAIL"))
    review.append(("compare shows B · Document model", "PASS" if has_docmodel else "FAIL"))
    review.append(("compare shows C · Vision AI", "PASS" if has_vision else "FAIL"))

    # Step 7 - Visualization
    page.get_by_text("7 · Visualization", exact=True).first.click()
    page.wait_for_timeout(3000)
    page.screenshot(path=str(SHOTS / "11_visualization.png"), full_page=True)
    has_chart = page.locator("[data-testid='stVegaLiteChart'], [data-testid='stArrowVegaLiteChart']").count()
    review.append(("visualization charts rendered", f"PASS ({has_chart} charts)" if has_chart else "FAIL"))

    # Step 8 - Publish
    page.get_by_text("8 · Publish", exact=True).first.click()
    page.wait_for_timeout(2500)
    page.screenshot(path=str(SHOTS / "12_publish.png"), full_page=True)
    has_confirm = page.get_by_text("I have reviewed the marks and confirm publication").count() > 0
    review.append(("publish confirmation gate present", "PASS" if has_confirm else "FAIL"))

    browser.close()

for item, status in review:
    print(f"  [{status}] {item}")
print(f"\nScreenshots saved to {SHOTS}")
