#!/usr/bin/env python
"""Verify the non-technical teacher experience: login gate then wizard."""

from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8502"
SHOTS = Path("reports") / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

checks = []


def check(name, ok):
    checks.append((name, "PASS" if ok else "FAIL"))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}", flush=True)


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, channel="msedge")
    page = browser.new_page(viewport={"width": 1500, "height": 950})
    page.goto(URL, wait_until="networkidle", timeout=60_000)
    try:
        page.wait_for_selector("text=Sign in to continue", timeout=90_000)
    except Exception:
        pass
    page.wait_for_timeout(3000)
    page.screenshot(path=str(SHOTS / "40_login.png"), full_page=True)

    check("login screen shown", page.get_by_text("Sign in to continue").count() > 0)
    check("default account hint shown", page.get_by_text("teacher / teacher123").count() > 0)

    # Fill login form
    inputs = page.locator('[data-testid="stTextInput"] input')
    inputs.nth(0).fill("teacher")
    inputs.nth(1).fill("teacher123")
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_timeout(6000)
    page.screenshot(path=str(SHOTS / "41_after_login.png"), full_page=True)

    check("logged in (wizard visible)",
          page.get_by_text("Exam", exact=False).count() > 0
          or page.get_by_text("1 · Examination", exact=True).count() > 0)
    check("signed-in banner", page.get_by_text("Signed in as", exact=False).count() > 0)

    # Step 1 content is friendly?
    check("friendly exam name label", page.get_by_text("Examination name", exact=False).count() > 0)
    check("answer key uploader", page.get_by_text("Answer key (required)", exact=False).count() > 0)
    check("advanced options in a collapsed expander",
          page.get_by_text("Advanced options", exact=True).count() > 0)

    # Navigate to step 3 (Process) - should show a friendly warning, not an error
    page.get_by_text("3 · Process", exact=True).first.click()
    page.wait_for_timeout(3000)
    check("friendly step-3 guidance",
          page.get_by_text("Step 1 first", exact=False).count() > 0
          or page.get_by_text("Step 2 first", exact=False).count() > 0
          or page.get_by_text("Process the scripts", exact=False).count() > 0)

    browser.close()

passed = sum(1 for _, s in checks if s == "PASS")
print(f"\nTEACHER EXPERIENCE: {passed}/{len(checks)} checks passed")
