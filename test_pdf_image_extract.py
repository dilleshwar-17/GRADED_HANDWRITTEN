#!/usr/bin/env python
"""Phase 14 Task 3 - test extracting page images from scanned PDFs with pdfminer.

Scanned answer-sheet PDFs are image-based; pdfminer exposes their embedded
images as LTImage objects. This avoids the poppler dependency entirely.
"""

import os
import sys

from pdfminer.high_level import extract_pages
from pdfminer.layout import LAParams, LTImage, LTFigure
from pdfminer.image import ImageWriter

PDF = sys.argv[1] if len(sys.argv) > 1 else r"data/dataset/Student_Pdf/Student_1.pdf"
OUT = "evaluation/pdf_render_test"
os.makedirs(OUT, exist_ok=True)


def iter_images(layout_obj):
    if isinstance(layout_obj, LTImage):
        yield layout_obj
    elif isinstance(layout_obj, LTFigure):
        for child in layout_obj:
            yield from iter_images(child)


writer = ImageWriter(OUT)

page_num = 0
image_count = 0
for page_layout in extract_pages(PDF, laparams=LAParams()):
    page_num += 1
    page_images = list(iter_images(page_layout))
    for img in page_images:
        try:
            saved = writer.export_image(img)
            image_count += 1
            print(f"page {page_num}: saved {saved}")
        except Exception as e:
            print(f"page {page_num}: image export failed - {type(e).__name__}: {e}")
    if not page_images:
        print(f"page {page_num}: no embedded images")

print()
print(f"PDF: {PDF}")
print(f"Pages: {page_num}")
print(f"Images exported: {image_count}")

# Validate the exported images can be opened
from PIL import Image
for f in sorted(os.listdir(OUT))[:5]:
    path = os.path.join(OUT, f)
    try:
        im = Image.open(path)
        print(f"  {f}: {im.size} {im.mode}")
    except Exception as e:
        print(f"  {f}: unreadable - {e}")
