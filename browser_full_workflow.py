#!/usr/bin/env python
"""Full in-browser workflow with robust navigation.

Creates an examination from the real files, uploads a script, processes it,
then reviews Compare and Visualization - driven entirely through the UI.
"""

from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

URL = "http://localhost:8502"
SHOTS = Path("reports") / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

QUESTION_PAPER = r"C:\Users\srira\Downloads\Question.pdf"
ANSWER_KEY = r"C:\Users\srira\Downloads\answerkey.txt"

# Small script so processing stays quick in the browser demo
SMALL_SCRIPT = str(Path("evaluation") / "images" / "original" / "test_answer.png")
if not Path(SMALL_SCRIPT).exists():
    Path(SMALL_SCRIPT).parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (600, 400), color="white").save(SMALL_SCRIPT)

results = []


def check(name, ok):
    results.append((name, "PASS" if ok else "FAIL"))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}", flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, channel="msedge")
    page = browser.new_page(viewport={"width": 1500, "height": 950})
    page.goto(URL, wait_until="networkidle", timeout=60_000)
    page.wait_for_selector("text=Handwritten Answer-Sheet Evaluation", timeout=60_000)

    def go_step(label: str, header: str) -> bool:
        for _ in range(3):
            page.get_by_text(label, exact=True).first.click()
            try:
                page.wait_for_selector(f"text={header}", timeout=10_000)
                page.wait_for_timeout(1500)
                return True
            except Exception:
                page.wait_for_timeout(1500)
        return False

    # ── Step 1 ─────────────────────────────────────────────────
    print("Step 1: examination setup", flush=True)
    page.wait_for_selector('[data-testid="stTextInput"] input', timeout=60_000)
    page.wait_for_timeout(2000)
    name = f"Browser Acceptance {__import__('time').strftime('%H%M%S')}"
    page.locator('[data-testid="stTextInput"] input').nth(0).fill(name)
    page.locator('[data-testid="stTextInput"] input').nth(1).fill("Data Science")

    file_inputs = page.locator('input[type="file"]')
    file_inputs.nth(0).set_input_files(QUESTION_PAPER)
    page.wait_for_timeout(3000)
    file_inputs.nth(1).set_input_files(ANSWER_KEY)
    page.wait_for_timeout(4000)

    check("answer key parsed in UI", page.get_by_text("Parsed", exact=False).count() > 0)
    page.get_by_role("button", name="Use this answer key").click()
    page.wait_for_timeout(3000)
    page.get_by_role("button", name="Create examination").click()
    page.wait_for_timeout(6000)
    check("examination created in UI", page.get_by_text("Examination #", exact=False).count() > 0)
    page.screenshot(path=str(SHOTS / "30_step1.png"), full_page=True)

    # ── Step 2 ─────────────────────────────────────────────────
    print("Step 2: script upload", flush=True)
    check("navigated to step 2", go_step("2 · Student Scripts", "Upload student answer scripts"))
    page.locator('input[type="file"]').first.set_input_files(SMALL_SCRIPT)
    page.wait_for_timeout(4000)
    page.get_by_role("button", name="Add to this examination").click()
    page.wait_for_timeout(4000)
    check("script queued", page.get_by_text("Queued scripts", exact=False).count() > 0)

    # ── Step 3 ─────────────────────────────────────────────────
    print("Step 3: processing", flush=True)
    check("navigated to step 3", go_step("3 · Process", "Process scripts"))
    process_button = page.get_by_role("button", name="Process 1 script(s)")
    if process_button.count() == 0:
        process_button = page.get_by_role("button", name="Process")
    process_button.first.click()
    page.wait_for_selector("text=Processed", timeout=900_000)
    page.wait_for_timeout(3000)
    check("pipeline processed the script", True)
    page.screenshot(path=str(SHOTS / "31_step3.png"), full_page=True)

    # ── Step 4 ─────────────────────────────────────────────────
    print("Step 4: compare", flush=True)
    check("navigated to step 4", go_step("4 · Compare", "Compare recognition approaches"))
    expanders = page.locator('[data-testid="stExpander"]')
    expander_count = expanders.count()
    if expander_count:
        expanders.first.click()
        page.wait_for_timeout(2500)
    page.screenshot(path=str(SHOTS / "32_step4_compare.png"), full_page=True)
    check(f"student panel present ({expander_count})", expander_count > 0)
    check("compare shows A Tesseract", page.get_by_text("A · Tesseract OCR").count() > 0)
    check("compare shows B document model", page.get_by_text("B · Document model").count() > 0)
    check("compare shows C Vision AI", page.get_by_text("C · Vision AI (text)").count() > 0)

    # ── Step 7 ─────────────────────────────────────────────────
    print("Step 7: visualization", flush=True)
    check("navigated to step 7", go_step("7 · Visualization", "Visualization"))
    heading = page.get_by_text("Final marks per student").count()
    check("visualization heading rendered", heading > 0)
    page.screenshot(path=str(SHOTS / "33_step7.png"), full_page=True)

    browser.close()

print()
passed = sum(1 for _, s in results if s == "PASS")
print(f"BROWSER WORKFLOW: {passed}/{len(results)} checks passed")