import hashlib
import io
from typing import Optional

import pytesseract
from PIL import Image


async def extract_text_ocr(pdf_bytes: bytes, pdf_hash: str, db_conn) -> str:
    """Extract text from scanned/image PDF via OCR; result is cached in pdf_cache table."""
    from db import pdf_cache as cache_mod

    cached = await cache_mod.get_cached_text(pdf_hash, db_conn)
    if cached:
        return cached

    from pdf2image import convert_from_bytes

    text = _run_ocr(pdf_bytes, dpi=200)
    if len(text.strip()) < 100:
        text = _run_ocr(pdf_bytes, dpi=300)

    page_count = _count_pages(pdf_bytes)
    await cache_mod.cache_text(pdf_hash, text, page_count, ocr_used=True, db_conn=db_conn)
    return text


def _run_ocr(pdf_bytes: bytes, dpi: int = 200) -> str:
    """Convert PDF pages to images and OCR each one."""
    from pdf2image import convert_from_bytes

    images = convert_from_bytes(pdf_bytes, dpi=dpi)
    parts = []
    for img in images:
        page_text = pytesseract.image_to_string(img, lang="ben+eng", config="--psm 6")
        parts.append(page_text)
    return "\n".join(parts)


def _count_pages(pdf_bytes: bytes) -> int:
    """Count pages in PDF bytes using pdfplumber."""
    try:
        import pdfplumber, io
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            return len(pdf.pages)
    except Exception:
        return 0
