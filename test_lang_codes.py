#!/usr/bin/env python
"""Test which Tesseract language codes actually work."""

from PIL import Image
import tempfile
import os
import pytesseract

img = Image.new('RGB', (400, 300), color='white')

langs_to_test = ['eng', 'en', 'tam', 'ta', 'ben', 'bn', 'hin', 'de', 'tel', 'te']

print("Testing Tesseract language codes:")
print("=" * 50)

for lang in langs_to_test:
    try:
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            img.save(tmp.name, format='PNG')
            tmp_path = tmp.name
        
        result = pytesseract.image_to_string(tmp.name, lang=lang)
        print(f"{lang:6s}: OK")
        os.unlink(tmp_path)
    except Exception as e:
        err_msg = str(e)
        if "language" in err_msg.lower():
            print(f"{lang:6s}: NOT INSTALLED")
        else:
            print(f"{lang:6s}: ERROR - {err_msg[:60]}")

print("=" * 50)