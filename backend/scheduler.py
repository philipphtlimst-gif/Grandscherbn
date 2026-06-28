from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from backend.config import settings

scheduler = AsyncIOScheduler(timezone="Europe/Vienna")


async def _sync_all():
    from backend.connectors.obsidian import ObsidianConnector
    from backend.connectors.apple_calendar import AppleCalendarConnector
    from backend.connectors.apple_reminders import AppleRemindersConnector
    from backend.connectors.email import EmailConnector
    from backend.connectors.telegram import TelegramConnector
    from backend.connectors.signal import SignalConnector
    from backend.db.database import SessionLocal
    from backend.db.models import SyncLog

    connectors = [
        AppleCalendarConnector(),
        AppleRemindersConnector(),
        EmailConnector(),
        TelegramConnector(),
        SignalConnector(),
    ]

    db = SessionLocal()
    try:
        for conn in connectors:
            if conn.enabled:
                result = await conn.sync()
                db.add(SyncLog(
                    connector=result.connector,
                    status=result.status,
                    items_synced=result.items_synced,
                    error=result.error,
                ))
        db.commit()
    finally:
        db.close()


async def _obsidian_index():
    """Vault-Indexierung läuft separat, da sie Embeddings braucht (RAM-intensiv)."""
    from backend.connectors.obsidian import ObsidianConnector
    conn = ObsidianConnector()
    if conn.enabled:
        await conn.sync()


async def _daily_briefing():
    from datetime import date
    from backend.db.database import SessionLocal
    from backend.db.models import CalendarEvent, Reminder
    from backend.ai.llm import chat
    from backend.ai.prompts import DAILY_BRIEFING
    from datetime import datetime

    if not settings.enable_daily_briefing:
        return

    today = date.today()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())

    db = SessionLocal()
    try:
        events = db.query(CalendarEvent).filter(
            CalendarEvent.start_time >= today_start,
            CalendarEvent.start_time <= today_end,
        ).order_by(CalendarEvent.start_time).all()

        reminders = db.query(Reminder).filter(
            Reminder.is_completed == False  # noqa: E712
        ).limit(10).all()

        events_text = "\n".join(
            f"- {e.start_time.strftime('%H:%M')} {e.title} ({e.location or 'kein Ort'})"
            for e in events
        ) or "Keine Termine heute"

        reminders_text = "\n".join(f"- {r.title}" for r in reminders) or "Keine offenen Erinnerungen"

        briefing = await chat([
            {"role": "user", "content": DAILY_BRIEFING.format(
                date=today.strftime("%A, %d. %B %Y"),
                events=events_text,
                reminders=reminders_text,
                city=settings.home_city,
                weather="(Wetter-Integration noch nicht aktiv)",
                messages="(Nachrichten-Sync läuft im Hintergrund)",
            )}
        ])
    finally:
        db.close()

    if settings.enable_obsidian:
        from backend.connectors.obsidian import ObsidianConnector
        obs = ObsidianConnector()
        if obs.vault_path and obs.vault_path.exists():
            path = f"Daily/{today.strftime('%Y-%m-%d')}.md"
            existing = obs.get_note(path)
            morning_section = f"## Morgen-Briefing\n\n{briefing}\n"
            if existing:
                content = f"{morning_section}\n{existing['content']}"
            else:
                content = morning_section
            obs.write_note(path, content, {"date": today.isoformat(), "type": "daily"})


async def _evening_journal_prompt():
    """Abend-Journal läuft client-seitig — hier nur ein Marker-Eintrag."""
    if not settings.enable_journal:
        return
    # Das eigentliche Journal wird über /api/journal durch Philipp ausgelöst.
    # Hier könnte später eine Browser-Push-Notification kommen.


async def _weekly_review():
    from datetime import date, timedelta
    from backend.db.database import SessionLocal
    from backend.db.models import CalendarEvent, Reminder
    from backend.ai.llm import chat
    from backend.ai.prompts import WEEKLY_REVIEW
    from datetime import datetime

    if not settings.enable_weekly_review:
        return

    today = date.today()
    week_start = today - timedelta(days=7)
    week_num = today.isocalendar()[1]

    db = SessionLocal()
    try:
        events = db.query(CalendarEvent).filter(
            CalendarEvent.start_time >= datetime.combine(week_start, datetime.min.time()),
            CalendarEvent.start_time <= datetime.combine(today, datetime.max.time()),
        ).order_by(CalendarEvent.start_time).all()

        done_rems = db.query(Reminder).filter(Reminder.is_completed == True).limit(20).all()  # noqa: E712
        open_rems = db.query(Reminder).filter(Reminder.is_completed == False).limit(20).all()  # noqa: E712

        events_text = "\n".join(
            f"- {e.start_time.strftime('%a %d.%m %H:%M')} {e.title}"
            for e in events
        ) or "Keine Termine"
        done_text = "\n".join(f"- {r.title}" for r in done_rems) or "Keine"
        open_text = "\n".join(f"- {r.title}" for r in open_rems) or "Keine"

        review = await chat([{"role": "user", "content": WEEKLY_REVIEW.format(
            week=week_num,
            date_range=f"{week_start.strftime('%d.%m')} – {today.strftime('%d.%m.%Y')}",
            events=events_text,
            completed_reminders=done_text,
            open_reminders=open_text,
            vault_changes="(Vault-Diff folgt in Phase 7)",
            messages="(Nachrichten-Zusammenfassung folgt in Phase 4)",
            contacts="(Kontakt-Gedächtnis folgt in Phase 9)",
        )}])
    finally:
        db.close()

    if settings.enable_obsidian:
        from backend.connectors.obsidian import ObsidianConnector
        obs = ObsidianConnector()
        if obs.vault_path and obs.vault_path.exists():
            path = f"Weekly Reviews/KW-{week_num:02d}-{today.year}.md"
            obs.write_note(path, review, {
                "week": week_num,
                "year": today.year,
                "type": "weekly_review",
            })


def setup_scheduler():
    # Alle 15 Minuten: Kalender, Reminders, Nachrichten sync
    scheduler.add_job(_sync_all, CronTrigger(minute="*/15"), id="sync_all", replace_existing=True)

    # Stündlich: Obsidian-Vault indexieren
    scheduler.add_job(_obsidian_index, CronTrigger(hour="*/1"), id="obsidian_index", replace_existing=True)

    # Täglich 07:00: Morning Briefing
    scheduler.add_job(
        _daily_briefing,
        CronTrigger(hour=settings.daily_briefing_hour, minute=settings.daily_briefing_minute),
        id="daily_briefing",
        replace_existing=True,
    )

    # Täglich 21:00: Abend-Journal-Marker
    scheduler.add_job(
        _evening_journal_prompt,
        CronTrigger(hour=settings.evening_journal_hour, minute=settings.evening_journal_minute),
        id="evening_journal",
        replace_existing=True,
    )

    # Sonntags 18:00: Weekly Review
    scheduler.add_job(
        _weekly_review,
        CronTrigger(day_of_week=settings.weekly_review_day, hour=settings.weekly_review_hour),
        id="weekly_review",
        replace_existing=True,
    )
