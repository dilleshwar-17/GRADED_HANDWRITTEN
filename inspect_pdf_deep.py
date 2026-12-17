#!/usr/bin/env python
"""Deep-inspect the first image XObject of a scanned student PDF."""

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
        for name, ref in xobjects.items():
            obj = resolve1(ref)
            print(f"Page {i} XObject '{name}':")
            if isinstance(obj, dict):
                for k, v in obj.items():
                    val = v
                    if hasattr(v, "get"):
                        val = f"<stream dict: {dict(v)}>"
                    print(f"  {k} = {val}")
            else:
                print(f"  type={type(obj)} value={obj}")
        if i >= 1:
            break
