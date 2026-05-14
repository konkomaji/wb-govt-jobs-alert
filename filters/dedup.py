import hashlib
from typing import Optional

from fuzzywuzzy import fuzz


def make_hash(source_url: str, notification_no: Optional[str], post_name: str) -> str:
    """SHA256 of pipe-joined key fields."""
    raw = f"{source_url}|{notification_no or ''}|{post_name}"
    return hashlib.sha256(raw.encode()).hexdigest()


async def is_duplicate(job: dict, db_conn) -> bool:
    """Layer 1 dedup: exact hash match."""
    row = await db_conn.execute_fetchall(
        "SELECT id FROM jobs WHERE hash = ?", (job["hash"],)
    )
    return len(row) > 0


async def find_fuzzy_match(job: dict, db_conn) -> Optional[dict]:
    """Layer 2 dedup: fuzzy post_name match within same source, last 30 days."""
    rows = await db_conn.execute_fetchall(
        "SELECT id, post_name, apply_end, pdf_url FROM jobs "
        "WHERE source_id = ? AND scraped_at >= date('now', '-30 days')",
        (job["source_id"],),
    )
    for row in rows:
        ratio = fuzz.ratio(job["post_name"].lower(), row[1].lower())
        if ratio >= 88:
            return {"id": row[0], "post_name": row[1], "apply_end": row[2], "pdf_url": row[3]}
    return None
