import asyncio
import logging

import yaml
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv

from db import store
from filters import eligibility as elig_mod
from notifier import telegram
from parsers import normalizer
from scrapers import (
    DeptScraper,
    DistrictScraper,
    MscwbScraper,
    PSUScraper,
    UniversityScraper,
    WBPSCScraper,
    WbprmsScraper,
)
from features import deadline_monitor

load_dotenv()
logging.basicConfig(level=logging.INFO)


def _load_config():
    with open("config/sources.yaml") as f:
        sources = yaml.safe_load(f)["sources"]
    with open("config/filters.yaml") as f:
        profile = yaml.safe_load(f)["profile"]
    with open("config/keywords.yaml") as f:
        keywords = yaml.safe_load(f)
    districts_raw = {}
    with open("config/districts.yaml") as f:
        for d in yaml.safe_load(f)["districts"]:
            districts_raw[d["id"]] = d
    return sources, profile, keywords, districts_raw


def _build_scraper(source: dict, districts_raw: dict):
    """Return the appropriate scraper instance for a source config entry."""
    layer = source["layer"]
    sid = source["id"]

    if sid == "wbpsc":
        return WBPSCScraper()
    if sid == "mscwb":
        return MscwbScraper()
    if sid == "wbprms":
        return WbprmsScraper()
    if layer == "district":
        dist_cfg = districts_raw.get(sid)
        if dist_cfg:
            return DistrictScraper(dist_cfg)
    if layer == "department":
        return DeptScraper(source)
    if layer == "psu":
        return PSUScraper(source)
    if layer == "university":
        return UniversityScraper(source)
    return None


async def run_source(source: dict, profile: dict, edu_hierarchy: dict, districts_raw: dict):
    """Scrape one source, normalize results, insert new jobs, send alerts."""
    scraper = _build_scraper(source, districts_raw)
    if not scraper:
        return

    db_conn = await store.get_connection()
    new_count = 0
    updated_count = 0
    error_msg = None

    try:
        raw_results = await scraper.scrape()
        for raw in raw_results:
            try:
                jobs = await normalizer.normalize(raw, db_conn)
                for job in jobs:
                    inserted = await store.insert_job(job, db_conn)
                    if inserted:
                        new_count += 1
                        match = elig_mod.match_job(job, profile, edu_hierarchy)
                        if match and match["score"] >= profile.get("min_match_score", 60):
                            await telegram.send_alert(job, match["score"])
                            rows = await db_conn.execute_fetchall(
                                "SELECT id FROM jobs WHERE hash = ?", (job["hash"],)
                            )
                            if rows:
                                await store.mark_notified(rows[0][0], "telegram", db_conn)
            except Exception as e:
                logging.warning(f"Error processing result from {source['id']}: {e}")

        await store.log_scrape_run(
            source["id"], "success", new_count, updated_count, db_conn=db_conn
        )
    except Exception as e:
        error_msg = str(e)
        logging.error(f"Source {source['id']} failed: {e}")
        await store.log_scrape_run(
            source["id"], "error", 0, 0, error_msg=error_msg, db_conn=db_conn
        )
    finally:
        await db_conn.close()


async def main():
    sources, profile, keywords, districts_raw = _load_config()
    edu_hierarchy = keywords.get("education_hierarchy", {})

    await store.init_db()

    scheduler = AsyncIOScheduler()

    for source in sources:
        if not source.get("active", True):
            continue
        hours = source.get("interval_hours", 24)
        scheduler.add_job(
            run_source,
            "interval",
            hours=hours,
            jitter=300,
            args=[source, profile, edu_hierarchy, districts_raw],
            id=source["id"],
            next_run_time=None,
        )

    scheduler.add_job(
        deadline_monitor.run_deadline_check,
        "cron",
        hour=9,
        minute=0,
        args=[None, profile, edu_hierarchy],
        id="daily_deadline_check",
    )

    scheduler.start()
    logging.info(f"Scheduler started with {len(sources)} sources.")

    for source in sources:
        if source.get("active", True):
            asyncio.create_task(run_source(source, profile, edu_hierarchy, districts_raw))

    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
