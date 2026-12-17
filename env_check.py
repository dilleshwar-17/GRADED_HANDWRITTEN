#!/usr/bin/env python
import os
import sys
import subprocess

print("=" * 60)
print("ENVIRONMENT VALIDATION REPORT")
print("=" * 60)
print()

# 1. Python version
print("1. PYTHON VERSION")
python_path = r"C:\Users\srira\AppData\Local\Programs\Python\Python314\python.exe"
result = subprocess.run([python_path, "--version"], capture_output=True, text=True)
print(f"   Command: {python_path} --version")
print(f"   Output: {result.stdout.strip()}")
print(f"   Status: {'PASS' if result.returncode == 0 else 'FAIL'}")
print()

# 2. Virtual environment
print("2. VIRTUAL ENVIRONMENT")
venv_path = os.path.join(os.getcwd(), ".venv", "Scripts", "activate.bat")
env_exists = os.path.exists(os.path.join(os.getcwd(), ".venv"))
print(f"   Virtual env exists: {env_exists}")
# Check if we're in a venv
current_venv = os.environ.get("VIRTUAL_ENV", "")
print(f"   Current VIRTUAL_ENV: {current_venv}")
print()

# 3. Project dependencies
print("3. PROJECT DEPENDENCIES")
req_path = os.path.join(os.getcwd(), "requirements.txt")
if os.path.exists(req_path):
    with open(req_path, "r") as f:
        reqs = f.read()
    print(f"   requirements.txt exists: YES")
    # Check key packages
    key_pkgs = ["fastapi", "sqlalchemy", "pytesseract", "openai", "pdf2image", "PIL"]
    for pkg in key_pkgs:
        result = subprocess.run(
            [python_path, "-c", f"import {pkg.split('.')[0]}; print(f'{pkg}: OK')"],
            capture_output=True, text=True
        )
        status = "OK" if result.returncode == 0 else "MISSING"
        print(f"   {pkg}: {status}")
else:
    print(f"   requirements.txt exists: NO")
print()

# 4. Poppler installation
print("4. POPPLER SYSTEM LIBRARY")
# Check for poppler executable
poppler_paths = [
    r"C:\Program Files\poppler\poppler\bin\pdftoppm.exe",
    r"C:\poppler\bin\pdftoppm.exe",
    r"C:\Program Files (x86)\poppler\poppler\bin\pdftoppm.exe",
]
poppler_found = False
for pp in poppler_paths:
    if os.path.exists(pp):
        poppler_found = True
        print(f"   Found: {pp}")
        # Try to run it
        result = subprocess.run([pp, "--version"], capture_output=True, text=True)
        print(f"   Version check: {'PASS' if result.returncode == 0 else 'FAIL'}")
        print(f"   Output: {result.stdout[:100] if result.stdout else 'no output'}")

if not poppler_found:
    print("   System poppler: NOT FOUND")
    # Check if in PATH
    result = subprocess.run(["where", "pdftoppm"], capture_output=True, text=True)
    if result.stdout:
        print(f"   In PATH: {result.stdout.strip()}")
    else:
        print("   In PATH: NO")
print()

# 5. Tesseract installation
print("5. TESSERACT OCR")
tesseract_path = r"C:\Program Files\Tesseract-OCT\tesseract.exe"
# Check common locations
tesseract_found = False
ts_paths = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]
for tp in ts_paths:
    if os.path.exists(tp):
        tesseract_found = True
        print(f"   Found: {tp}")
        result = subprocess.run([tp, "--version"], capture_output=True, text=True)
        print(f"   Version: {result.stdout[:80] if result.stdout else 'unknown'}")
        break

if not tesseract_found:
    print("   Tesseract: NOT FOUND in common locations")
    # Check PATH
    result = subprocess.run(["where", "tesseract"], capture_output=True, text=True)
    if result.stdout:
        print(f"   In PATH: {result.stdout.strip()}")
    else:
        print("   In PATH: NO")

# Check tessdata
print()
print("   TESSERACT LANGUAGE PACKS")
tessdata_dirs = [
    r"C:\Program Files\Tesseract-OCR\tessdata",
    r"C:\Program Files (x86)\Tesseract-OCR\tessdata",
    os.path.join(os.getcwd(), "tessdata"),
]
for td in tessdata_dirs:
    if os.path.isdir(td):
        langs = os.listdir(td)
        print(f"   tessdata dir: {td}")
        print(f"   Available languages: {', '.join(sorted(langs)[:10])}...")
print()

# 6. Environment variables
print("6. ENVIRONMENT VARIABLES")
import_env_vars = ["TESSDATA_PREFIX", "OPENAI_API_KEY", "PATH"]
for var in import_env_vars:
    val = os.environ.get(var, "<not set>")
    print(f"   {var}: {val}")
print()

# 7. Database initialisation
print("7. DATABASE INITIALISATION")
try:
    sys.path.insert(0, os.getcwd())
    from app.db import init_db, get_db
    # Just verify the module can be imported
    print("   app.db module: IMPORTABLE")
    # Try initializing
    # init_db()  # Commented to avoid side effects in this check
    print("   Database initialization: MODULE AVAILABLE")
except Exception as e:
    print(f"   app.db module: IMPORT ERROR - {type(e).__name__}: {str(e)[:100]}")
print()

# 8. Storage permissions
print("8. STORAGE PERMISSIONS")
storage_dir = os.path.join(os.getcwd(), "storage", "originals")
uploads_dir = os.path.join(os.getcwd(), "data", "uploads")
for d in [storage_dir, uploads_dir]:
    exists = os.path.exists(d)
    writable = os.access(d, os.W_OK) if exists else "N/A"
    print(f"   {d}: exists={exists}, writable={writable}")
print()

# 9. PDF-to-image test with actual student PDF
print("9. PDF-TO-IMAGE CONVERSION TEST")
# Test with a student PDF from the dataset
student_pdf_dir = os.path.join(os.getcwd(), "data", "dataset", "Student_Pdf")
if os.path.isdir(student_pdf_dir):
    pdf_files = [f for f in os.listdir(student_pdf_dir) if f.endswith(".pdf")][:1]
    if pdf_files:
        test_pdf = os.path.join(student_pdf_dir, pdf_files[0])
        print(f"   Testing with: {pdf_files[0]}")
        # Try pdf2image
        try:
            import pdf2image
            images = pdf2image.convert_from_path(test_pdf, dpi=150)
            print(f"   pdf2image.convert_from_path: SUCCESS - {len(images)} pages")
        except Exception as e:
            print(f"   pdf2image.convert_from_path: FAILED - {type(e).__name__}: {str(e)[:80]}")
        
        # Try direct image open
        try:
            from PIL import Image
            img = Image.open(test_pdf)
            print(f"   PIL Image.open: SUCCESS - format={img.format}, size={img.size}")
        except Exception as e:
            print(f"   PIL Image.open: FAILED - {type(e).__name__}: {str(e)[:80]}")
    else:
        print("   No PDF files found in Student_Pdf directory")
else:
    print("   Student_Pdf directory: NOT FOUND")
print()

print("=" * 60)
print("ENVIRONMENT VALIDATION COMPLETE")
print("=" * 60)