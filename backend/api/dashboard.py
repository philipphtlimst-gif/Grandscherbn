from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import and_
from backend.db.database import get_db
from backend.db.models import CalendarEvent, Reminder, Message
from datetime import datetime

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard")
async def get_dashboard(db: Session = Depends(get_db)):
    today = date.today()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())

    events = db.query(CalendarEvent).filter(
        and_(CalendarEvent.start_time >= today_start, CalendarEvent.start_time <= today_end)
    ).order_by(CalendarEvent.start_time).all()

    reminders = db.query(Reminder).filter(
        Reminder.is_completed == False  # noqa: E712
    ).order_by(Reminder.due_date.nullsfirst()).limit(20).all()

    unread_count = db.query(Message).filter(Message.is_read == False).count()  # noqa: E712

    return {
        "date": today.isoformat(),
        "events": [
            {
                "id": e.id,
                "title": e.title,
                "start": e.start_time.isoformat(),
                "end": e.end_time.isoformat(),
                "location": e.location,
                "calendar": e.calendar_name,
                "all_day": e.is_all_day,
            }
            for e in events
        ],
        "reminders": [
            {
                "id": r.id,
                "title": r.title,
                "list": r.list_name,
                "due": r.due_date.isoformat() if r.due_date else None,
            }
            for r in reminders
        ],
        "unread_messages": unread_count,
    }
