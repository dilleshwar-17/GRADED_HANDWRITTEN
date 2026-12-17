# Model & Dependency Installation - Windows

## Verified Environment

| Component | Verified State |
|-----------|----------------|
| OS | Windows 11, 16 GB RAM, CPU only |
| Python | 3.14.6 (`C:\Users\srira\AppData\Local\Programs\Python\Python314\python.exe`) |
| Tesseract | 5.5.3 at `C:\Program Files\Tesseract-OCR\tesseract.exe` |
| Tesseract languages | English only (`eng.traineddata`) |
| Poppler | NOT INSTALLED (blocked - see below) |
| OpenCV | NOT INSTALLED (download too slow on this network) |

## Tesseract OCR

```powershell
# Already installed. Verify:
& "C:\Program Files\Tesseract-OCR\tesseract.exe" --version

# TESSDATA_PREFIX must point at the tessdata folder:
$env:TESSDATA_PREFIX = "C:\Program Files\Tesseract-OCR\tessdata"
```

The application resolves the tessdata directory automatically by checking
that a candidate actually contains `.traineddata` files.

### Additional Indian language packs

```powershell
# Download e.g. tam.traineddata, ben.traineddata, hin.traineddata,
# tel.traineddata from https://github.com/tesseract-ocr/tessdata
# and copy them into C:\Program Files\Tesseract-OCR\tessdata
# Then use ISO 639-2 codes: eng, tam, ben, hin, tel
```

Only English is currently installed. Do not claim multilingual OCR support
without the corresponding traineddata file.

## Poppler (PDF rendering) - BLOCKED in this environment

PDFs cannot be converted to images without poppler. `pdfminer` can count pages
and extract metadata but cannot rasterise scanned PDFs.

**Manual installation (requires network access):**
1. Download from https://github.com/oschwartz106/POPPLER-windows/releases
2. Extract to `C:\Program Files\poppler\poppler\bin\`
3. Add `C:\Program Files\poppler\poppler\bin` to the system PATH
4. Restart all consoles, then verify: `pdftoppm --version`

**Alternative once available:** `pip install pymupdf` (a pure-wheel renderer
that avoids poppler).

## OpenCV (optional)

```powershell
pip install opencv-python-headless
```

Fallback: Pillow (installed) covers resizing, blur, rotation and thresholding.

## OpenAI Vision API (deferred)

Set the key in `.env` (never commit it):

```
OPENAI_API_KEY=sk-...
```

Without a valid key, approaches C and D report `blocked_pending_api_key` and
heuristic grading is used - clearly labelled as heuristic, never presented as
Vision AI output.

## Python packages

```powershell
pip install fastapi uvicorn sqlalchemy pydantic python-dotenv pydantic-settings `
            pytesseract pillow pdfminer.six pdf2image openpyxl pandas pytest httpx streamlit
```
