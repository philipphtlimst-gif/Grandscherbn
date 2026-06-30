from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_
from pydantic import BaseModel
from backend.db.database import get_db
from backend.db.models import CalendarEvent

router = APIRouter(prefix="/api/calendar", tags=["calendar"])


@router.get("")
async def get_events(
    start: str = Query(None),
    end: str = Query(None),
    db: Session = Depends(get_db),
):
    if start:
        start_dt = datetime.fromisoformat(start)
    else:
        start_dt = datetime.combine(date.today(), datetime.min.time())

    if end:
        end_dt = datetime.fromisoformat(end)
    else:
        end_dt = start_dt + timedelta(days=7)

    events = db.query(CalendarEvent).filter(
        and_(CalendarEvent.start_time >= start_dt, CalendarEvent.start_time <= end_dt)
    ).order_by(CalendarEvent.start_time).all()

    return [
        {
            "id": e.id,
            "title": e.title,
            "calendar": e.calendar_name,
            "start": e.start_time.isoformat(),
            "end": e.end_time.isoformat(),
            "location": e.location,
            "notes": e.notes,
            "all_day": e.is_all_day,
        }
        for e in events
    ]


class NewEvent(BaseModel):
    title: str
    start: str
    end: str
    calendar_name: str = "Privat"
    location: str = ""
    notes: str = ""


@router.post("")
async def add_event(req: NewEvent, db: Session = Depends(get_db)):
    """Fügt einen Termin über AppleScript in den Apple Calendar ein."""
    from backend.utils.applescript import run
    import hashlib

    start_dt = datetime.fromisoformat(req.start)
    end_dt = datetime.fromisoformat(req.end)

    # AppleScript Date-Format
    def fmt(dt: datetime) -> str:
        return dt.strftime("%d.%m.%Y %H:%M:%S")

    script = f"""
tell application "Calendar"
    tell calendar "{req.calendar_name}"
        make new event with properties {{summary:"{req.title}", start date:date "{fmt(start_dt)}", end date:date "{fmt(end_dt)}", location:"{req.location}", description:"{req.notes}"}}
    end tell
end tell
"""
    try:
        run(script)
    except Exception as e:
        return {"ok": False, "error": str(e)}

    uid = hashlib.sha1(f"{req.title}{req.start}".encode()).hexdigest()
    db.add(CalendarEvent(
        uid=uid,
        title=req.title,
        calendar_name=req.calendar_name,
        start_time=start_dt,
        end_time=end_dt,
        location=req.location,
        notes=req.notes,
    ))
    db.commit()
    return {"ok": True}


@router.post("/sync")
async def sync_calendar():
    from backend.connectors.apple_calendar import AppleCalendarConnector
    result = await AppleCalendarConnector().sync()
    return {"status": result.status, "items_synced": result.items_synced, "error": result.error}
