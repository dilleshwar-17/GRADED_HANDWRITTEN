#!/usr/bin/env python
"""Inspect PDF page resources for image XObjects."""

import sys
from pdfminer.pdfparser import PDFParser
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdftypes import resolve1
from pdfminer.pdfpage import PDFPage

PDF = sys.argv[1] if len(sys.argv) > 1 else r"data/dataset/Student_Pdf/Student_1.pdf"

with open(PDF, "rb") as f:
    parser = PDFParser(f)
    doc = PDFDocument(parser)

    for i, page in enumerate(PDFPage.create_pages(doc), start=1):
        resources = resolve1(page.resources) or {}
        xobjects = resolve1(resources.get("XObject")) or {}
        print(f"Page {i}: {len(xobjects)} XObjects")
        for name, ref in xobjects.items():
            obj = resolve1(ref)
            subtype = obj.get("Subtype") if isinstance(obj, dict) else None
            width = obj.get("Width") if isinstance(obj, dict) else None
            height = obj.get("Height") if isinstance(obj, dict) else None
            filter_ = obj.get("Filter") if isinstance(obj, dict) else None
            print(f"  {name}: subtype={subtype} {width}x{height} filter={filter_}")
        if i >= 2:
            break
