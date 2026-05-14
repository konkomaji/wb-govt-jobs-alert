from datetime import datetime
from pathlib import Path
from typing import Optional

import aiosqlite

from filters import dedup, eligibility as elig_mod


async def get_connection(db_path: str = "wb_govt_jobs.db") -> aiosqlite.Connection:
    """Open SQLite DB in WAL mode and return connection."""
    conn = await aiosqlite.connect(db_path)
    await conn.execute("PRAGMA journal_mode=WAL")
    conn.row_factory = aiosqlite.Row
    return conn


async def init_db(db_path: str = "wb_govt_jobs.db"):
    """Read schema.sql and create all tables if they don't exist."""
    schema = Path("db/schema.sql").read_text()
    conn = await get_connection(db_path)
    await conn.executescript(schema)
    await conn.commit()
    await conn.close()


async def insert_job(job: dict, db_conn) -> bool:
    """Insert job into DB. Returns True if new insert, False if skipped or updated."""
    if not job.get("is_permanent"):
        return False

    if await dedup.is_duplicate(job, db_conn):
        return False

    fuzzy = await dedup.find_fuzzy_match(job, db_conn)
    if fuzzy:
        await update_job(fuzzy["id"], job, db_conn)
        return False

    now = datetime.utcnow().isoformat()
    await db_conn.execute(
        """INSERT INTO jobs (
            source_id, source_name, source_url, layer, post_name, department,
            district, vacancies, notification_no, published_date, apply_start,
            apply_end, exam_date, pay_level, min_education, age_limit_general,
            apply_mode, pdf_url, full_text, cadre_type, post_type, is_permanent,
            parsed_ok, update_count, hash, scraped_at, notified
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            job["source_id"], job["source_name"], job["source_url"], job["layer"],
            job["post_name"], job.get("department"), job.get("district"),
            job.get("vacancies"), job.get("notification_no"), job.get("published_date"),
            job.get("apply_start"), job.get("apply_end"), job.get("exam_date"),
            job.get("pay_level"), job.get("min_education"), job.get("age_limit_general"),
            job.get("apply_mode"), job.get("pdf_url"), job.get("full_text"),
            job.get("cadre_type", "state"), job.get("post_type"),
            int(job.get("is_permanent", True)), int(job.get("parsed_ok", False)),
            0, job["hash"], now, 0,
        ),
    )
    await db_conn.commit()
    return True


async def update_job(existing_id: int, new_job: dict, db_conn):
    """Update changed fields on existing job and log changes in job_changes."""
    existing_rows = await db_conn.execute_fetchall(
        "SELECT apply_end, pdf_url, vacancies, exam_date FROM jobs WHERE id = ?",
        (existing_id,),
    )
    if not existing_rows:
        return
    existing = existing_rows[0]
    fields = ["apply_end", "pdf_url", "vacancies", "exam_date"]
    now = datetime.utcnow().isoformat()

    for i, field in enumerate(fields):
        old_val = existing[i]
        new_val = new_job.get(field)
        if str(old_val) != str(new_val):
            await db_conn.execute(
                """INSERT INTO job_changes (job_id, field_changed, old_value, new_value, changed_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (existing_id, field, str(old_val), str(new_val), now),
            )

    await db_conn.execute(
        "UPDATE jobs SET apply_end=?, pdf_url=?, update_count=update_count+1, notified=0 WHERE id=?",
        (new_job.get("apply_end"), new_job.get("pdf_url"), existing_id),
    )
    await db_conn.commit()


async def log_scrape_run(
    source_id: str,
    status: str,
    new_jobs: int,
    updated_jobs: int = 0,
    error_msg: Optional[str] = None,
    db_conn=None,
):
    """Record one scrape run in scrape_log table."""
    if db_conn is None:
        return
    now = datetime.utcnow().isoformat()
    await db_conn.execute(
        """INSERT INTO scrape_log (source_id, run_at, status, new_jobs, updated_jobs, error_msg)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (source_id, now, status, new_jobs, updated_jobs, error_msg),
    )
    await db_conn.commit()


async def get_matched_jobs(
    profile: dict, edu_hierarchy: dict, db_conn, days_ahead: int = 60
) -> list[dict]:
    """Fetch unnotified permanent jobs with future deadlines, score against profile."""
    rows = await db_conn.execute_fetchall(
        """SELECT * FROM jobs
           WHERE is_permanent = 1
             AND notified = 0
             AND (apply_end IS NULL OR apply_end >= date('now'))
             AND (apply_end IS NULL OR apply_end <= date('now', ? || ' days'))
           ORDER BY apply_end ASC""",
        (str(days_ahead),),
    )
    results = []
    for row in rows:
        job = dict(row)
        match = elig_mod.match_job(job, profile, edu_hierarchy)
        if match:
            results.append({"job": job, "score": match["score"], "reasons": match["reasons"]})
    results.sort(key=lambda x: x["score"], reverse=True)
    return results


async def mark_notified(job_id: int, channel: str, db_conn):
    """Record alert sent and mark job as notified."""
    now = datetime.utcnow().isoformat()
    await db_conn.execute(
        "INSERT INTO alerts_sent (job_id, channel, sent_at) VALUES (?, ?, ?)",
        (job_id, channel, now),
    )
    await db_conn.execute("UPDATE jobs SET notified=1 WHERE id=?", (job_id,))
    await db_conn.commit()
