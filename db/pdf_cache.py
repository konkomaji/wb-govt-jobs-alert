from datetime import datetime
from typing import Optional


async def get_cached_text(pdf_hash: str, db_conn) -> Optional[str]:
    """Return cached OCR text if available, else None."""
    rows = await db_conn.execute_fetchall(
        "SELECT extracted_text FROM pdf_cache WHERE pdf_hash = ?",
        (pdf_hash,),
    )
    if rows:
        return rows[0][0]
    return None


async def cache_text(pdf_hash: str, text: str, page_count: int, ocr_used: bool, db_conn):
    """Insert or replace cached PDF text."""
    await db_conn.execute(
        """INSERT OR REPLACE INTO pdf_cache
           (pdf_hash, extracted_text, page_count, ocr_used, cached_at)
           VALUES (?, ?, ?, ?, ?)""",
        (pdf_hash, text, page_count, int(ocr_used), datetime.utcnow().isoformat()),
    )
    await db_conn.commit()
