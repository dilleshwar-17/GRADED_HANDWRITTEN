# Troubleshooting

## Tesseract

### "Error opening data file .../en.traineddata" or "Failed loading language"
**Cause:** `TESSDATA_PREFIX` points at the wrong directory, or an ISO 639-1
code (`en`) is used instead of the ISO 639-2 code (`eng`).

**Fix:**
```powershell
$env:TESSDATA_PREFIX = "C:\Program Files\Tesseract-OCR\tessdata"
```
Use `languages=["eng"]`, not `["en"]`. The engine now auto-resolves a tessdata
directory that actually contains `.traineddata` files.

### "tesseract is not installed or it's not in your PATH"
The app sets `pytesseract.pytesseract.tesseract_cmd` from `TESSERACT_CMD`.
Verify: `& "C:\Program Files\Tesseract-OCR\tesseract.exe" --version`.

## PDF Processing

### "PDFInfoNotInstalledError: Is poppler installed and in PATH?"
**Cause:** poppler is not installed - the known blocker in this environment.
**Options:**
1. Install poppler manually (see `docs/model-installation-windows.md`) and add
   its `bin` folder to PATH.
2. `pip install pymupdf` (if network allows) and render with PyMuPDF.
3. Upload page images (PNG/JPG) instead of PDFs until then.

### PDFs are scanned but text extraction is empty
Scanned PDFs are images - `pdfminer` returns no text. Use page counting/
metadata only, or rasterise with poppler.

## Database

### "Error binding parameter: type 'Version' is not supported"
Tesseract returns a `packaging.version.Version` object. The engine converts
it with `str()` - if you see this, some code path bypassed that conversion.

### Stale schema after model changes
SQLite has no migrations by default. Delete `data/database.sqlite` (dev only)
and restart, or introduce Alembic.

## Vision AI

### "Incorrect API key provided" (401)
The `.env` key is a placeholder. Set a real key:
```
OPENAI_API_KEY=sk-...
```
Without it, approaches C/D report `blocked_pending_api_key` and grading uses
the labelled heuristic fallback. This is expected behaviour, not a crash.

## Pytest

### Session ends with a DLL ImportError from hypothesis
The hypothesis plugin's native DLL is blocked by application-control policy.
`pytest.ini` sets `-p no:hypothesispytest`. If you still see it, run:
```powershell
python -m pytest -p no:hypothesispytest
```

## Encoding

### "UnicodeEncodeError: 'charmap' codec can't encode character"
Windows cp1252 consoles cannot print emoji/checkmarks. Use ASCII output, or:
```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```
