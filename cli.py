import asyncio
import csv
import json
import os
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import typer
import yaml
from dotenv import load_dotenv, set_key
from rich.console import Console
from rich.table import Table
from rich import box

load_dotenv()

app = typer.Typer(help="WB Govt Jobs Alert CLI")
console = Console()


def _load_profile() -> dict:
    with open("config/filters.yaml") as f:
        return yaml.safe_load(f)["profile"]


def _save_profile(profile: dict):
    with open("config/filters.yaml", "w") as f:
        yaml.dump({"profile": profile}, f, default_flow_style=False, allow_unicode=True)


def _load_keywords() -> dict:
    with open("config/keywords.yaml") as f:
        return yaml.safe_load(f)


def _days_left(apply_end: Optional[str]) -> int:
    if not apply_end:
        return 999
    try:
        d = datetime.strptime(apply_end, "%Y-%m-%d").date()
        return max((d - date.today()).days, 0)
    except Exception:
        return 999


def _deadline_style(days: int) -> str:
    if days <= 7:
        return "bold red"
    if days <= 14:
        return "yellow"
    return "green"


@app.command()
def setup():
    """Interactive first-run: set profile, create database."""
    console.print("[bold cyan]WB Govt Jobs Alert — Setup[/bold cyan]")
    profile = _load_profile()

    profile["age"] = int(typer.prompt("Your age", default=str(profile.get("age", 0))))
    cats = ["UR", "SC", "ST", "OBC-A", "OBC-B", "EWS"]
    cat = typer.prompt(f"Category ({'/'.join(cats)})", default=profile.get("category", "UR"))
    profile["category"] = cat if cat in cats else "UR"
    profile["education"] = typer.prompt("Education key (e.g. graduation, hs_class_xii)", default=profile.get("education", "graduation"))
    profile["district"] = typer.prompt("Your district (for boost scoring)", default=profile.get("district", ""))
    profile["block"] = typer.prompt("Your block (optional)", default=profile.get("block", ""))
    profile["min_match_score"] = int(typer.prompt("Minimum match score (0-100)", default=str(profile.get("min_match_score", 60))))

    _save_profile(profile)

    token = typer.prompt("Telegram Bot Token (leave blank to skip)", default="")
    chat_id = typer.prompt("Telegram Chat ID (leave blank to skip)", default="")
    if token:
        set_key(".env", "TELEGRAM_BOT_TOKEN", token)
    if chat_id:
        set_key(".env", "TELEGRAM_CHAT_ID", chat_id)

    asyncio.run(_init_db())
    console.print("[bold green]Setup complete! Run: python cli.py run[/bold green]")


async def _init_db():
    from db.store import init_db
    await init_db()


@app.command()
def profile(update: bool = typer.Option(False, "--update", help="Re-run interactive setup")):
    """Show current profile settings."""
    if update:
        setup()
        return
    p = _load_profile()
    t = Table("Field", "Value", box=box.SIMPLE)
    for k, v in p.items():
        t.add_row(str(k), str(v))
    console.print(t)


@app.command()
def run(source: Optional[str] = typer.Option(None, "--source", help="Run specific source ID only")):
    """Scrape sources and store new jobs."""
    asyncio.run(_run(source))


async def _run(source_id: Optional[str]):
    import yaml
    from db.store import get_connection, init_db
    from filters.eligibility import match_job
    from parsers.normalizer import normalize
    from scheduler import _build_scraper, _load_config

    sources, profile, keywords, districts_raw = _load_config()
    edu_hierarchy = keywords.get("education_hierarchy", {})
    await init_db()

    if source_id:
        sources = [s for s in sources if s["id"] == source_id]
        if not sources:
            console.print(f"[red]Source '{source_id}' not found[/red]")
            raise typer.Exit(1)

    from rich.progress import track
    for source in track(sources, description="Scraping..."):
        if not source.get("active", True):
            continue
        scraper = _build_scraper(source, districts_raw)
        if not scraper:
            continue
        db_conn = await get_connection()
        try:
            raw_results = await scraper.scrape()
            new = 0
            for raw in raw_results:
                jobs = await normalize(raw, db_conn)
                for job in jobs:
                    from db.store import insert_job
                    if await insert_job(job, db_conn):
                        new += 1
                        console.print(f"[green]NEW: {job['post_name']} ({source['id']})[/green]")
            console.print(f"[white]{source['id']}: +{new} new jobs[/white]")
        except Exception as e:
            console.print(f"[red]{source['id']} error: {e}[/red]")
        finally:
            await db_conn.close()


@app.command()
def jobs(
    layer: Optional[str] = typer.Option(None, "--layer"),
    district: Optional[str] = typer.Option(None, "--district"),
    days: int = typer.Option(60, "--days"),
    match_only: bool = typer.Option(False, "--match-only"),
    offline_only: bool = typer.Option(False, "--offline-only"),
):
    """List jobs from the database."""
    asyncio.run(_jobs(layer, district, days, match_only, offline_only))


async def _jobs(layer, district, days, match_only, offline_only):
    from db.store import get_connection
    from filters.eligibility import match_job

    profile = _load_profile()
    keywords = _load_keywords()
    edu_hierarchy = keywords.get("education_hierarchy", {})

    db_conn = await get_connection()
    query = "SELECT * FROM jobs WHERE is_permanent=1 AND (apply_end IS NULL OR apply_end >= date('now'))"
    params = []
    if days:
        query += f" AND (apply_end IS NULL OR apply_end <= date('now', '{days} days'))"
    if layer:
        query += " AND layer = ?"
        params.append(layer)
    if district:
        query += " AND district LIKE ?"
        params.append(f"%{district}%")
    if offline_only:
        query += " AND apply_mode = 'offline'"
    query += " ORDER BY apply_end ASC LIMIT 200"

    rows = await db_conn.execute_fetchall(query, params)
    await db_conn.close()

    t = Table("POST NAME", "SOURCE", "LAYER", "DISTRICT", "PAY", "DEADLINE", "DAYS LEFT", "MATCH", box=box.SIMPLE)
    for row in rows:
        job = dict(zip([
            "id","source_id","source_name","source_url","layer","post_name","department","district",
            "vacancies","notification_no","published_date","apply_start","apply_end","exam_date",
            "pay_level","min_education","age_limit_general","apply_mode","pdf_url","full_text",
            "cadre_type","post_type","is_permanent","parsed_ok","update_count","hash","scraped_at","notified"
        ], row))
        if match_only:
            match = match_job(job, profile, edu_hierarchy)
            if not match or match["score"] < profile.get("min_match_score", 60):
                continue
            score_str = str(match["score"])
        else:
            score_str = "-"

        dl = _days_left(job.get("apply_end"))
        style = _deadline_style(dl)
        dl_str = f"[{style}]{dl}d[/{style}]" if dl < 999 else "-"

        t.add_row(
            (job.get("post_name") or "")[:50],
            job.get("source_name") or "",
            job.get("layer") or "",
            job.get("district") or "State",
            (job.get("pay_level") or "")[:20],
            job.get("apply_end") or "N/A",
            dl_str,
            score_str,
        )
    console.print(t)


@app.command()
def deadlines(urgent: bool = typer.Option(False, "--urgent")):
    """Show jobs sorted by deadline. --urgent shows only ≤7 days."""
    asyncio.run(_deadlines(urgent))


async def _deadlines(urgent: bool):
    from db.store import get_connection

    db_conn = await get_connection()
    q = "SELECT post_name, source_name, apply_end FROM jobs WHERE is_permanent=1 AND apply_end IS NOT NULL AND apply_end >= date('now') ORDER BY apply_end ASC"
    rows = await db_conn.execute_fetchall(q)
    await db_conn.close()

    t = Table("POST NAME", "SOURCE", "DEADLINE", "DAYS LEFT", box=box.SIMPLE)
    for row in rows:
        post_name, source_name, apply_end = row
        dl = _days_left(apply_end)
        if urgent and dl > 7:
            continue
        style = _deadline_style(dl)
        t.add_row(
            (post_name or "")[:55],
            source_name or "",
            apply_end or "N/A",
            f"[{style}]{dl}d[/{style}]",
        )
    console.print(t)


@app.command()
def calendar(weeks: int = typer.Option(8, "--weeks")):
    """Show upcoming exam and application deadlines."""
    asyncio.run(_calendar(weeks))


async def _calendar(weeks: int):
    from db.store import get_connection
    from features.exam_calendar import get_calendar

    db_conn = await get_connection()
    items = await get_calendar(db_conn, weeks_ahead=weeks)
    await db_conn.close()

    t = Table("POST NAME", "SOURCE", "EXAM DATE", "APPLY BY", "DAYS TO EXAM", "DAYS TO APPLY", box=box.SIMPLE)
    for item in items:
        t.add_row(
            (item["post_name"] or "")[:45],
            item["source_name"] or "",
            item["exam_date"] or "-",
            item["apply_end"] or "-",
            str(item["days_to_exam"]) if item["days_to_exam"] is not None else "-",
            str(item["days_to_apply"]) if item["days_to_apply"] is not None else "-",
        )
    console.print(t)


@app.command()
def changes():
    """Show recently updated/modified job notifications."""
    asyncio.run(_changes())


async def _changes():
    from db.store import get_connection

    db_conn = await get_connection()
    rows = await db_conn.execute_fetchall(
        """SELECT j.post_name, j.source_name, c.field_changed, c.old_value, c.new_value, c.changed_at
           FROM job_changes c JOIN jobs j ON c.job_id = j.id
           ORDER BY c.changed_at DESC LIMIT 50"""
    )
    await db_conn.close()

    t = Table("POST NAME", "SOURCE", "FIELD", "OLD", "NEW", "WHEN", box=box.SIMPLE)
    for row in rows:
        t.add_row(*[str(v or "") for v in row])
    console.print(t)


@app.command()
def stats():
    """Show scrape log: each source, last run, status, job counts."""
    asyncio.run(_stats())


async def _stats():
    from db.store import get_connection

    db_conn = await get_connection()
    rows = await db_conn.execute_fetchall(
        """SELECT source_id, run_at, status, new_jobs, updated_jobs, error_msg
           FROM scrape_log
           ORDER BY run_at DESC LIMIT 200"""
    )
    await db_conn.close()

    t = Table("SOURCE", "RUN AT", "STATUS", "NEW", "UPDATED", "ERROR", box=box.SIMPLE)
    for row in rows:
        source_id, run_at, status, new_jobs, updated_jobs, error_msg = row
        style = "red" if status == "error" else "white"
        t.add_row(
            f"[{style}]{source_id}[/{style}]",
            run_at or "",
            f"[{style}]{status}[/{style}]",
            str(new_jobs),
            str(updated_jobs),
            (error_msg or "")[:40],
        )
    console.print(t)


@app.command()
def digest():
    """Manually trigger deadline digest Telegram message."""
    asyncio.run(_digest())


async def _digest():
    from db.store import get_connection, get_matched_jobs
    from notifier.telegram import send_digest

    profile = _load_profile()
    keywords = _load_keywords()
    edu_hierarchy = keywords.get("education_hierarchy", {})

    db_conn = await get_connection()
    matched = await get_matched_jobs(profile, edu_hierarchy, db_conn, days_ahead=7)
    await db_conn.close()

    await send_digest(matched)
    console.print(f"[green]Digest sent for {len(matched)} jobs[/green]")


@app.command()
def export(
    format: str = typer.Option("csv", "--format"),
    output: str = typer.Option("wb_govt_jobs_export", "--output"),
):
    """Export matched jobs to CSV or JSON file."""
    asyncio.run(_export(format, output))


async def _export(fmt: str, output: str):
    from db.store import get_connection, get_matched_jobs

    profile = _load_profile()
    keywords = _load_keywords()
    edu_hierarchy = keywords.get("education_hierarchy", {})

    db_conn = await get_connection()
    matched = await get_matched_jobs(profile, edu_hierarchy, db_conn, days_ahead=365)
    await db_conn.close()

    jobs_list = [m["job"] for m in matched]

    if fmt == "json":
        fname = output if output.endswith(".json") else output + ".json"
        with open(fname, "w", encoding="utf-8") as f:
            json.dump(jobs_list, f, ensure_ascii=False, indent=2)
    else:
        fname = output if output.endswith(".csv") else output + ".csv"
        if not jobs_list:
            console.print("[yellow]No matched jobs to export[/yellow]")
            return
        with open(fname, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=jobs_list[0].keys())
            writer.writeheader()
            writer.writerows(jobs_list)

    console.print(f"[green]Exported {len(jobs_list)} jobs to {fname}[/green]")


if __name__ == "__main__":
    app()
