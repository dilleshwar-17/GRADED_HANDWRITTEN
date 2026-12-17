# Phase 14 - Browser Automation Review

**Date:** Sat Dec 12 2026  
**Tool:** Playwright 1.66.0 (Python) driving **Microsoft Edge** (`channel="msedge"`)

## Installation Results

| Component | Result |
|-----------|--------|
| `pip install playwright` | ✅ Installed (42.7 MB) |
| `playwright install chromium` | ✅ Downloaded Chrome for Testing 314 MiB + headless shell 126 MiB |
| `chromium.launch()` | ❌ `spawn UNKNOWN` - Chromium executables blocked by the machine's Application Control policy |
| `chromium.launch(channel="msedge")` | ✅ **Works** - Edge is a signed Microsoft binary and is allowed |

## Browser Review of the Teacher UI (http://localhost:8502)

Executed with Edge headless, viewport 1500×950:

| Check | Result |
|-------|--------|
| App title renders | PASS |
| Step 1 · Examination clickable | PASS |
| Step 2 · Student Scripts clickable | PASS |
| Step 3 · Process clickable | PASS |
| Step 4 · Compare clickable | PASS |
| Step 5 · Final Output & Scoring clickable | PASS |
| Step 6 · Excel Sheet clickable | PASS |
| Step 7 · Visualization clickable | PASS |
| Step 8 · Publish clickable | PASS |
| Examination name field present | PASS |
| Answer key uploader present | PASS |
| Student scripts uploader present | PASS |

Screenshots: `reports/screenshots/00_home.png` and `01..08_*.png`.

## Notes

- `use_container_width` deprecation warnings appear in the Streamlit log
  (cosmetic; will be replaced before removal in 2025-12-31... already past,
  but Streamlit still supports it).
- The browser runs headless; screenshots are the visual evidence.
