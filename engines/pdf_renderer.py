"""PDF page rendering for the evaluation platform.

Rendering strategy (in priority order):
1. PyMuPDF (fitz) - full rasterisation at arbitrary DPI, if importable.
2. pdfminer embedded-image extraction - works for scanned PDFs (the common
   case for answer sheets), which store each page as a single JPEG/PNG
   XObject. DPI is inherent to the scan.
3. Explicit error - never a silent placeholder.

Original documents are never modified; all output goes to a separate
directory and each page image is named after the source PDF hash.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from typing import List, Optional

from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdfpage import PDFPage
from pdfminer.pdfparser import PDFParser
from pdfminer.pdftypes import resolve1

DEFAULT_DPI = int(__import__("os").environ.get("PDF_RENDER_DPI", "120"))


@dataclass
class RenderedPage:
    """One rendered page image."""

    page_number: int          # 1-based, always in document order
    image_path: Optional[str]
    width: Optional[int] = None
    height: Optional[int] = None
    method: str = ""          # "pymupdf" | "pdfminer-embedded-image"
    error: Optional[str] = None


@dataclass
class RenderResult:
    """Result of rendering a whole PDF."""

    source_path: str
    source_hash: str
    page_count: int = 0
    pages: List[RenderedPage] = field(default_factory=list)
    method: str = ""
    errors: List[str] = field(default_factory=list)

    @property
    def success(self) -> bool:
        return bool(self.pages) and all(p.image_path for p in self.pages)


def _file_hash(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _render_with_pymupdf(pdf_path: str, out_dir: str, dpi: int) -> Optional[List[RenderedPage]]:
    """Render every page with PyMuPDF. Returns None if PyMuPDF is unusable."""
    try:
        import fitz  # PyMuPDF
    except Exception:
        return None

    try:
        pages: List[RenderedPage] = []
        doc = fitz.open(pdf_path)
        try:
            for index in range(doc.page_count):
                page = doc[index]
                pix = page.get_pixmap(dpi=dpi)
                out_path = os.path.join(out_dir, f"page_{index + 1:04d}.png")
                pix.save(out_path)
                pages.append(RenderedPage(
                    page_number=index + 1,
                    image_path=out_path,
                    width=pix.width,
                    height=pix.height,
                    method="pymupdf",
                ))
        finally:
            doc.close()
        return pages
    except Exception:
        return None


def _render_with_pdfminer(pdf_path: str, out_dir: str) -> List[RenderedPage]:
    """Extract embedded page images with pdfminer (scanned PDFs).

    Each page's first XObject with Subtype /Image is exported. DCTDecode
    streams are written as .jpg, everything else as decoded .png/.bin
    depending on the filter.
    """
    pages: List[RenderedPage] = []

    with open(pdf_path, "rb") as f:
        parser = PDFParser(f)
        document = PDFDocument(parser)

        for index, page in enumerate(PDFPage.create_pages(document), start=1):
            page_entry = RenderedPage(page_number=index, image_path=None)
            try:
                resources = resolve1(page.resources) or {}
                xobjects = resolve1(resources.get("XObject")) or {}

                exported = False
                for _name, ref in xobjects.items():
                    obj = resolve1(ref)
                    if not isinstance(obj, dict):
                        continue
                    if str(obj.get("Subtype", "")).lstrip("/") != "Image":
                        continue

                    width = obj.get("Width")
                    height = obj.get("Height")
                    filters = obj.get("Filter")
                    filter_list = filters if isinstance(filters, list) else [filters]
                    filter_names = [str(x).lstrip("/") for x in filter_list if x]

                    data = obj.get_data()
                    if not data:
                        continue

                    if filter_names and filter_names[0] == "DCTDecode":
                        ext = ".jpg"
                    elif filter_names and filter_names[0] in ("JPXDecode",):
                        ext = ".jp2"
                    else:
                        ext = ".bin"

                    out_path = os.path.join(out_dir, f"page_{index:04d}{ext}")
                    with open(out_path, "wb") as img_file:
                        img_file.write(data)

                    page_entry.image_path = out_path
                    page_entry.width = width
                    page_entry.height = height
                    page_entry.method = "pdfminer-embedded-image"
                    exported = True
                    break

                if not exported:
                    page_entry.error = "no embedded image on page"
            except Exception as exc:  # per-page failure never kills the run
                page_entry.error = f"{type(exc).__name__}: {exc}"
            pages.append(page_entry)

    return pages


def render_pdf(
    pdf_path: str,
    output_dir: str,
    dpi: int = DEFAULT_DPI,
) -> RenderResult:
    """Render all pages of a PDF to images.

    Args:
        pdf_path: source PDF (never modified)
        output_dir: directory for page images (created if needed)
        dpi: target DPI when the renderer supports it

    Returns:
        RenderResult with one RenderedPage per page, in document order.
    """
    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(pdf_path)

    source_hash = _file_hash(pdf_path)
    out_dir = os.path.join(output_dir, source_hash[:16])
    os.makedirs(out_dir, exist_ok=True)

    result = RenderResult(source_path=pdf_path, source_hash=source_hash)

    # Expected page count from the document itself (for validation)
    try:
        with open(pdf_path, "rb") as f:
            parser = PDFParser(f)
            doc = PDFDocument(parser)
            result.page_count = sum(1 for _ in PDFPage.create_pages(doc))
    except Exception as exc:
        result.errors.append(f"page count failed: {exc}")

    # 1) PyMuPDF
    pages = _render_with_pymupdf(pdf_path, out_dir, dpi)
    if pages:
        result.method = "pymupdf"
    else:
        # 2) embedded-image extraction
        pages = _render_with_pdfminer(pdf_path, out_dir)
        result.method = "pdfminer-embedded-image"

    result.pages = pages

    # Validation: page count must match (no silently dropped pages)
    if result.page_count and len(pages) != result.page_count:
        result.errors.append(
            f"page-count mismatch: expected {result.page_count}, rendered {len(pages)}"
        )
    for p in pages:
        if p.error:
            result.errors.append(f"page {p.page_number}: {p.error}")

    return result
