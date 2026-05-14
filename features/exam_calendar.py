from datetime import date, datetime


async def get_calendar(db_conn, weeks_ahead: int = 8) -> list[dict]:
    """Return upcoming jobs sorted by exam_date or apply_end within weeks_ahead."""
    days = weeks_ahead * 7
    rows = await db_conn.execute_fetchall(
        """SELECT post_name, source_name, exam_date, apply_end
           FROM jobs
           WHERE is_permanent = 1
             AND (
               (exam_date IS NOT NULL AND exam_date <= date('now', ? || ' days'))
               OR (apply_end IS NOT NULL AND apply_end <= date('now', ? || ' days'))
             )
           ORDER BY COALESCE(exam_date, apply_end) ASC""",
        (str(days), str(days)),
    )

    today = date.today()
    result = []
    for row in rows:
        post_name, source_name, exam_date, apply_end = row

        days_to_exam = None
        if exam_date:
            try:
                ed = datetime.strptime(exam_date, "%Y-%m-%d").date()
                days_to_exam = (ed - today).days
            except Exception:
                pass

        days_to_apply = None
        if apply_end:
            try:
                ad = datetime.strptime(apply_end, "%Y-%m-%d").date()
                days_to_apply = (ad - today).days
            except Exception:
                pass

        result.append({
            "post_name": post_name,
            "source_name": source_name,
            "exam_date": exam_date,
            "apply_end": apply_end,
            "days_to_exam": days_to_exam,
            "days_to_apply": days_to_apply,
        })
    return result
