import hashlib
import io
from typing import Optional

import httpx
import pdfplumber
import yaml

from parsers import pdf_text, pdf_ocr, multi_post
from filters import contractual as contractual_mod


def _load_keywords() -> dict:
    with open("config/keywords.yaml") as f:
        return yaml.safe_load(f)


KEYWORDS = _load_keywords()


def _make_hash(source_url: str, notification_no: Optional[str], post_name: str) -> str:
    raw = f"{source_url}|{notification_no or ''}|{post_name}"
    return hashlib.sha256(raw.encode()).hexdigest()


async def _download_pdf(url: str) -> Optional[bytes]:
    """Download PDF bytes; return None if > 8 MB or on error."""
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=60) as client:
            async with client.stream("GET", url) as resp:
                cl = int(resp.headers.get("content-length", 0))
                if cl > 8 * 1024 * 1024:
                    return None
                chunks = []
                async for chunk in resp.aiter_bytes():
                    chunks.append(chunk)
                    if sum(len(c) for c in chunks) > 8 * 1024 * 1024:
                        return None
                return b"".join(chunks)
    except Exception:
        return None


async def normalize(raw: dict, db_conn) -> list[dict]:
    """Download PDF if available, extract all fields, return list of normalized job dicts.

    Returns a list because one PDF may contain multiple post entries.
    """
    full_text = ""
    pdf_bytes = None
    pdf_hash = None

    if raw.get("pdf_url"):
        pdf_bytes = await _download_pdf(raw["pdf_url"])
        if pdf_bytes:
            pdf_hash = hashlib.sha256(pdf_bytes).hexdigest()
            try:
                with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                    full_text = "\n".join(
                        page.extract_text() or "" for page in pdf.pages
                    )
            except Exception:
                full_text = ""
            if len(full_text.strip()) < 80:
                full_text = await pdf_ocr.extract_text_ocr(pdf_bytes, pdf_hash, db_conn)
    if not full_text:
        full_text = raw.get("raw_html", "")

    norm_text = pdf_text.normalise_text(full_text)
    chunks = multi_post.split_posts(norm_text)
    results = []

    for chunk in chunks:
        post_name = (
            pdf_text.extract_post_name(chunk)
            or raw.get("post_name", "")
        )
        if not post_name:
            continue

        notification_no = pdf_text.extract_notification_no(chunk)
        apply_end = pdf_text.extract_apply_end(chunk)
        exam_date = pdf_text.extract_exam_date(chunk)
        pay_level = pdf_text.extract_pay(chunk)
        min_education = pdf_text.extract_min_education(
            chunk, KEYWORDS.get("education_keywords", {})
        )
        age_limit = pdf_text.extract_age_limit(chunk)
        vacancy_count = pdf_text.extract_vacancy_count(chunk)
        apply_mode = pdf_text.detect_apply_mode(chunk)

        parsed_ok = bool(post_name and apply_end)

        is_permanent = raw.get("is_permanent_hint", True)
        if is_permanent:
            is_permanent = contractual_mod.check_permanent(chunk, KEYWORDS)

        job = {
            "source_id": raw["source_id"],
            "source_name": raw["source_name"],
            "source_url": raw["source_url"],
            "layer": raw["layer"],
            "post_name": post_name,
            "department": raw.get("department"),
            "district": raw.get("district"),
            "vacancies": vacancy_count,
            "notification_no": notification_no,
            "published_date": raw.get("published_date"),
            "apply_start": None,
            "apply_end": apply_end,
            "exam_date": exam_date,
            "pay_level": pay_level,
            "min_education": min_education,
            "age_limit_general": age_limit,
            "apply_mode": apply_mode,
            "pdf_url": raw.get("pdf_url"),
            "full_text": chunk,
            "cadre_type": "state",
            "post_type": None,
            "is_permanent": is_permanent,
            "parsed_ok": parsed_ok,
            "update_count": 0,
            "hash": _make_hash(raw["source_url"], notification_no, post_name),
        }
        results.append(job)

    return results
