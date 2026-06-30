from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from backend.config import settings

scheduler = AsyncIOScheduler(timezone="Europe/Vienna")


async def _sync_messages():
    """Alle Nachrichten-Connectors (Telegram Long-Poll, E-Mail IMAP, Signal)."""
    from backend.connectors.email import EmailConnector
    from backend.connectors.telegram import TelegramConnector
    from backend.connectors.signal import SignalConnector
    from backend.db.database import SessionLocal
    from backend.db.models import SyncLog

    connectors = [
        TelegramConnector(),
        EmailConnector(),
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


async def _sync_apple():
    """Apple-Kalender, Reminders, Notes."""
    from backend.connectors.apple_calendar import AppleCalendarConnector
    from backend.connectors.apple_reminders import AppleRemindersConnector
    from backend.connectors.apple_notes import AppleNotesConnector
    from backend.db.database import SessionLocal
    from backend.db.models import SyncLog

    connectors = [
        AppleCalendarConnector(),
        AppleRemindersConnector(),
        AppleNotesConnector(),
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
    """Vault-Indexierung separat wegen RAM (Embeddings)."""
    from backend.connectors.obsidian import ObsidianConnector
    conn = ObsidianConnector()
    if conn.enabled:
        await conn.sync()


async def _daily_briefing():
    from datetime import date, datetime
    from backend.db.database import SessionLocal
    from backend.db.models import CalendarEvent, Reminder, Message
    from backend.ai.llm import chat
    from backend.ai.prompts import DAILY_BRIEFING
    from backend.connectors.weather import WeatherConnector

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

        unread_msgs = db.query(Message).filter(
            Message.is_read == False  # noqa: E712
        ).order_by(Message.timestamp.desc()).limit(5).all()

        events_text = "\n".join(
            f"- {e.start_time.strftime('%H:%M')} {e.title}" + (f" ({e.location})" if e.location else "")
            for e in events
        ) or "Keine Termine heute"

        reminders_text = "\n".join(f"- {r.title}" for r in reminders) or "Keine offenen Erinnerungen"

        msgs_text = "\n".join(
            f"- {m.sender_name or m.sender} ({m.source}): {m.body[:80]}..."
            for m in unread_msgs
        ) or "Keine ungelesenen Nachrichten"
    finally:
        db.close()

    weather_conn = WeatherConnector()
    weather = await weather_conn.get_current() if weather_conn.enabled else {}
    weather_text = (
        f"{weather.get('description', '').capitalize()}, {weather.get('temp', '?')}°C, "
        f"Wind {weather.get('wind_speed', '?')} km/h"
        if weather and "error" not in weather
        else "Wetter-Integration nicht aktiv (ENABLE_WEATHER=true + API-Key setzen)"
    )
    moto_rec = weather_conn.motorcycle_recommendation(weather) if weather_conn.enabled else ""

    briefing = await chat([{"role": "user", "content": DAILY_BRIEFING.format(
        date=today.strftime("%A, %d. %B %Y"),
        events=events_text,
        reminders=reminders_text,
        city=settings.home_city,
        weather=weather_text + (f"\nEmpfehlung: {moto_rec}" if moto_rec else ""),
        messages=msgs_text,
    )}])

    if settings.enable_obsidian:
        from backend.connectors.obsidian import ObsidianConnector
        obs = ObsidianConnector()
        if obs.vault_path and obs.vault_path.exists():
            path = f"Daily/{today.strftime('%Y-%m-%d')}.md"
            existing = obs.get_note(path)
            morning = f"## Morgen-Briefing\n\n{briefing}\n"
            content = (morning + "\n" + existing["content"]) if existing else morning
            obs.write_note(path, content, {"date": today.isoformat(), "type": "daily"})


async def _evening_journal_prompt():
    """Marker — das Journal öffnet sich client-seitig um 21:00."""
    if not settings.enable_journal:
        return
    # Frontend-seitig wird ein Banner/Popup gezeigt.
    # Hier könnte später eine WebSocket-Notification kommen.


async def _weekly_review():
    from datetime import date, timedelta, datetime
    from backend.db.database import SessionLocal
    from backend.db.models import CalendarEvent, Reminder, Message
    from backend.ai.llm import chat
    from backend.ai.prompts import WEEKLY_REVIEW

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

        done_rems = db.query(Reminder).filter(Reminder.is_completed == True).limit(30).all()  # noqa: E712
        open_rems = db.query(Reminder).filter(Reminder.is_completed == False).limit(30).all()  # noqa: E712

        week_msgs = db.query(Message).filter(
            Message.timestamp >= datetime.combine(week_start, datetime.min.time())
        ).order_by(Message.timestamp.desc()).limit(50).all()

        events_text = "\n".join(
            f"- {e.start_time.strftime('%a %d.%m %H:%M')} {e.title}"
            for e in events
        ) or "Keine Termine"
        done_text = "\n".join(f"- {r.title}" for r in done_rems) or "Keine"
        open_text = "\n".join(f"- {r.title}" for r in open_rems) or "Keine"

        msg_senders = {}
        for m in week_msgs:
            key = m.sender_name or m.sender
            msg_senders[key] = msg_senders.get(key, 0) + 1
        msgs_text = "\n".join(f"- {name}: {count} Nachrichten" for name, count in msg_senders.items()) or "Keine"
    finally:
        db.close()

    review = await chat([{"role": "user", "content": WEEKLY_REVIEW.format(
        week=week_num,
        date_range=f"{week_start.strftime('%d.%m')} – {today.strftime('%d.%m.%Y')}",
        events=events_text,
        completed_reminders=done_text,
        open_reminders=open_text,
        vault_changes="(Vault-Diff wird in späterem Update automatisch ermittelt)",
        messages=msgs_text,
        contacts=msgs_text,
    )}])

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
    # Nachrichten: alle 5 Minuten (Telegram Long-Poll, E-Mail, Signal)
    scheduler.add_job(_sync_messages, CronTrigger(minute="*/5"), id="sync_messages", replace_existing=True)

    # Apple-Daten: alle 15 Minuten
    scheduler.add_job(_sync_apple, CronTrigger(minute="*/15"), id="sync_apple", replace_existing=True)

    # Obsidian-Vault: stündlich (RAM-schonend)
    scheduler.add_job(_obsidian_index, CronTrigger(hour="*/1"), id="obsidian_index", replace_existing=True)

    # Daily Briefing: täglich 07:00
    scheduler.add_job(
        _daily_briefing,
        CronTrigger(hour=settings.daily_briefing_hour, minute=settings.daily_briefing_minute),
        id="daily_briefing",
        replace_existing=True,
    )

    # Abend-Journal-Marker: täglich 21:00
    scheduler.add_job(
        _evening_journal_prompt,
        CronTrigger(hour=settings.evening_journal_hour, minute=settings.evening_journal_minute),
        id="evening_journal",
        replace_existing=True,
    )

    # Weekly Review: Sonntags 18:00
    scheduler.add_job(
        _weekly_review,
        CronTrigger(day_of_week=settings.weekly_review_day, hour=settings.weekly_review_hour),
        id="weekly_review",
        replace_existing=True,
    )
