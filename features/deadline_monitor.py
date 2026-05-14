from notifier import telegram


async def run_deadline_check(db_conn, profile: dict, edu_hierarchy: dict):
    """Find all matched jobs closing within 7 days and send a Telegram digest."""
    from db.store import get_matched_jobs

    matched = await get_matched_jobs(profile, edu_hierarchy, db_conn, days_ahead=7)
    if matched:
        await telegram.send_digest(matched)
