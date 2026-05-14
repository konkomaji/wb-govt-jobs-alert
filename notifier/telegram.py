import os
from datetime import date, datetime
from typing import Optional

from dotenv import load_dotenv
from telegram import Bot

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")


def days_left(job: dict) -> int:
    """Days remaining until apply_end; 999 if no deadline."""
    if not job.get("apply_end"):
        return 999
    try:
        deadline = datetime.strptime(job["apply_end"], "%Y-%m-%d").date()
        remaining = (deadline - date.today()).days
        return max(remaining, 0)
    except Exception:
        return 999


def format_message(job: dict, score: int, changes: Optional[list] = None) -> str:
    """Format a Telegram notification message for a matched job."""
    dl = days_left(job)
    urgency = "🔴" if dl <= 7 else ("⚠️" if dl <= 14 else "🔔")
    match_label = "✅ HIGH MATCH" if score >= 80 else "◑ MATCH"
    mode_icons = {"online": "🌐", "offline": "📮", "walk-in": "🚶", "unknown": "📋"}
    mode_icon = mode_icons.get(job.get("apply_mode", "unknown"), "📋")

    change_line = ""
    if changes:
        change_line = f"\n🔄 UPDATED: {', '.join(changes)}"

    district_tag = (job.get("district") or "statelevel").replace(" ", "")
    layer_tag = (job.get("layer") or "").replace("-", "")

    return (
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{urgency} {match_label}{change_line}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📋 POST    : {job.get('post_name', 'N/A')}\n"
        f"🏛️ SOURCE  : {job.get('source_name', 'N/A')}\n"
        f"📍 LAYER   : {(job.get('layer') or '').upper()} | {job.get('district') or 'State-Level'}\n"
        f"💰 PAY     : {job.get('pay_level') or 'See notification'}\n"
        f"🎓 EDU REQ : {job.get('min_education') or 'See notification'}\n"
        f"{mode_icon} APPLY  : {(job.get('apply_mode') or 'unknown').upper()}\n"
        f"📅 DEADLINE: {job.get('apply_end') or 'N/A'} ({dl} days left)\n"
        f"🔗 PDF     : {job.get('pdf_url') or 'See source site'}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"#WBGovtJob #{layer_tag} #{district_tag}"
    )


async def send_alert(job: dict, score: int, changes: Optional[list] = None):
    """Send single job alert to configured Telegram chat."""
    if not BOT_TOKEN or not CHAT_ID:
        return
    bot = Bot(token=BOT_TOKEN)
    msg = format_message(job, score, changes)
    await bot.send_message(chat_id=CHAT_ID, text=msg)


async def send_digest(jobs: list[dict]):
    """Send consolidated digest of jobs closing within 7 days."""
    if not BOT_TOKEN or not CHAT_ID or not jobs:
        return
    bot = Bot(token=BOT_TOKEN)
    lines = [f"⏰ DEADLINE ALERT — {len(jobs)} jobs closing this week\n"]
    for item in jobs:
        j = item if "post_name" in item else item.get("job", item)
        dl = days_left(j)
        lines.append(
            f"• {j.get('post_name', 'N/A')} | {j.get('source_name', '')} | "
            f"{j.get('apply_end', 'N/A')} ({dl}d)"
        )
    await bot.send_message(chat_id=CHAT_ID, text="\n".join(lines))
