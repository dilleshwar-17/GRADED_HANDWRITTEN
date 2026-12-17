"""Download Indian language tessdata packs for Tesseract OCR."""
import urllib.request
import os

# Target directory
tessdata_dir = r"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten\graded_handwritten\tessdata"
os.makedirs(tessdata_dir, exist_ok=True)

# Languages to try with their ISO codes
languages = [
    ("tamil", "taml"),
    ("bengali", "beng"),
    ("devanagari", "deva"),
    ("telugu", "telu"),
    ("punjabi", "guru"),
]

print("Downloading tessdata files...")
for lang_code in ["taml"]:  # Start with Tamil since it worked
    for url_try in [
        f"https://raw.githubusercontent.com/tesseract-ocr/tessdata/main/{lang_code}.traineddata",
        f"https://raw.githubusercontent.com/tesseract-ocr/tessdata/5.5.0/{lang_code}.traineddata",
    ]:
        try:
            filepath = os.path.join(tessdata_dir, f"{lang_code}.traineddata")
            urllib.request.urlretrieve(url_try, filepath)
            size = os.path.getsize(filepath)
            if size > 0:
                print(f"✅ {lang_code}: {size} bytes - DOWNLOADED")
            else:
                os.remove(filepath)
                print(f"⚠️ {lang_code}: empty file removed")
        except Exception as e:
            print(f"❌ {lang_code}: failed ({str(e)[:50]})")
            filepath = os.path.join(tessdata_dir, f"{lang_code}.traineddata")
            if os.path.exists(filepath):
                os.remove(filepath)

# Now try the remaining languages
for lang_code in ["beng", "deva", "telu", "guru"]:
    success = False
    for url_try in [
        f"https://raw.githubusercontent.com/tesseract-ocr/tessdata/main/{lang_code}.traineddata",
        f"https://raw.githubusercontent.com/tesseract-ocr/tessdata/5.5.0/{lang_code}.traineddata",
    ]:
        try:
            filepath = os.path.join(tessdata_dir, f"{lang_code}.traineddata")
            urllib.request.urlretrieve(url_try, filepath)
            size = os.path.getsize(filepath)
            if size > 0:
                print(f"✅ {lang_code}: {size} bytes - DOWNLOADED")
                success = True
                break
            else:
                os.remove(filepath)
        except Exception:
            filepath = os.path.join(tessdata_dir, f"{lang_code}.traineddata")
            if os.path.exists(filepath):
                os.remove(filepath)
    if not success:
        print(f"❌ {lang_code}: all download attempts failed")

print("\nFinal tessdata directory contents:")
for f in sorted(os.listdir(tessdata_dir)):
    fpath = os.path.join(tessdata_dir, f)
    size = os.path.getsize(fpath) if os.path.isfile(fpath) else "dir"
    print(f"  - {f} ({size})")
