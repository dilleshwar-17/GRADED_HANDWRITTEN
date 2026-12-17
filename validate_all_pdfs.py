#!/usr/bin/env python
"""Phase 14 Task 3 - render all 50 original student PDFs and validate.

Never touches Corrected_Pdf. Originals are read-only inputs.
Writes evaluation/pdf_validation_results.json
"""

import json
import os
import time

from engines.pdf_renderer import render_pdf

os.chdir(os.path.dirname(os.path.abspath(__file__)))

PDF_DIR = os.path.join("data", "dataset", "Student_Pdf")
OUT_DIR = os.path.join("evaluation", "rendered_pages")

pdfs = sorted(f for f in os.listdir(PDF_DIR) if f.endswith(".pdf"))
print(f"Rendering {len(pdfs)} original student PDFs")
print(f"Output: {OUT_DIR}")
print()

results = []
total_pages = 0
total_images = 0
failures = []
start = time.time()

for name in pdfs:
    path = os.path.join(PDF_DIR, name)
    try:
        r = render_pdf(path, OUT_DIR)
        ok_pages = sum(1 for p in r.pages if p.image_path)
        total_pages += r.page_count
        total_images += ok_pages
        status = "OK" if r.success and not r.errors else ("PARTIAL" if ok_pages else "FAILED")
        print(f"  {name}: {r.page_count} pages, {ok_pages} images, method={r.method}, status={status}")
        if r.errors:
            for e in r.errors[:2]:
                print(f"      error: {e}")
        if status != "OK":
            failures.append({"pdf": name, "status": status, "errors": r.errors})
        results.append({
            "pdf": name,
            "source_hash": r.source_hash,
            "page_count": r.page_count,
            "images_rendered": ok_pages,
            "method": r.method,
            "errors": r.errors,
            "pages": [
                {"page": p.page_number, "image": p.image_path,
                 "width": p.width, "height": p.height, "error": p.error}
                for p in r.pages
            ],
        })
    except Exception as exc:
        print(f"  {name}: EXCEPTION {type(exc).__name__}: {exc}")
        failures.append({"pdf": name, "status": "EXCEPTION", "errors": [str(exc)]})

elapsed = time.time() - start
summary = {
    "pdfs_total": len(pdfs),
    "pdfs_ok": len(pdfs) - len(failures),
    "pdfs_failed": len(failures),
    "pages_total": total_pages,
    "page_images_rendered": total_images,
    "elapsed_seconds": round(elapsed, 2),
    "method": results[0]["method"] if results else None,
    "failures": failures,
}
print()
print("=" * 60)
print(f"PDFs OK: {summary['pdfs_ok']}/{summary['pdfs_total']}")
print(f"Pages: {total_pages}, page images rendered: {total_images}")
print(f"Elapsed: {elapsed:.1f}s")
print("=" * 60)

with open(os.path.join("evaluation", "pdf_validation_results.json"), "w") as f:
    json.dump({"summary": summary, "per_pdf": results}, f, indent=2)
print("Saved evaluation/pdf_validation_results.json")
