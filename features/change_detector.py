from filters import dedup


async def check_for_changes(job: dict, db_conn) -> list[str]:
    """Compare job against existing DB record; return list of changed field names."""
    existing = await dedup.find_fuzzy_match(job, db_conn)
    if not existing:
        return []

    changed = []
    fields_to_check = ["apply_end", "vacancies", "pdf_url", "exam_date"]
    for field in fields_to_check:
        if str(existing.get(field)) != str(job.get(field)):
            changed.append(field)
    return changed
