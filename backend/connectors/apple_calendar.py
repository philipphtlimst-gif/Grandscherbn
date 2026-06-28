import json
import hashlib
from datetime import datetime, date, timedelta
from backend.connectors.base import Connector, SyncResult
from backend.config import settings
from backend.db.database import SessionLocal
from backend.db.models import CalendarEvent
from backend.utils.applescript import run


_FETCH_SCRIPT = """
set output to ""
set today to current date
set startDate to today - 1 * days
set endDate to today + 30 * days

tell application "Calendar"
    repeat with aCal in calendars
        set calName to name of aCal
        set evts to (every event of aCal whose start date >= startDate and start date <= endDate)
        repeat with evt in evts
            set evtTitle to summary of evt
            set evtStart to start date of evt as string
            set evtEnd to end date of evt as string
            set evtLoc to ""
            try
                set evtLoc to location of evt
            end try
            set evtNotes to ""
            try
                set evtNotes to description of evt
            end try
            set output to output & calName & "|||" & evtTitle & "|||" & evtStart & "|||" & evtEnd & "|||" & evtLoc & "|||" & evtNotes & "\\n"
        end repeat
    end repeat
end tell
return output
"""


class AppleCalendarConnector(Connector):
    name = "apple_calendar"

    def __init__(self):
        self.enabled = settings.enable_apple_calendar

    async def health_check(self) -> bool:
        try:
            run('tell application "Calendar" to return name of first calendar')
            return True
        except Exception:
            return False

    async def sync(self) -> SyncResult:
        if not self.enabled:
            return self.disabled_result()
        try:
            raw = run(_FETCH_SCRIPT)
        except Exception as e:
            return SyncResult(connector=self.name, status="error", error=str(e))

        db = SessionLocal()
        synced = 0
        try:
            for line in raw.strip().splitlines():
                parts = line.split("|||")
                if len(parts) < 6:
                    continue
                cal_name, title, start_str, end_str, location, notes = parts[:6]
                try:
                    start = datetime.strptime(start_str.strip(), "%A, %d. %B %Y at %H:%M:%S")
                    end = datetime.strptime(end_str.strip(), "%A, %d. %B %Y at %H:%M:%S")
                except ValueError:
                    continue

                uid = hashlib.sha1(f"{cal_name}{title}{start_str}".encode()).hexdigest()
                existing = db.query(CalendarEvent).filter(CalendarEvent.uid == uid).first()
                if existing:
                    existing.start_time = start
                    existing.end_time = end
                    existing.location = location.strip()
                    existing.notes = notes.strip()
                    existing.synced_at = datetime.utcnow()
                else:
                    db.add(CalendarEvent(
                        uid=uid,
                        title=title.strip(),
                        calendar_name=cal_name.strip(),
                        start_time=start,
                        end_time=end,
                        location=location.strip(),
                        notes=notes.strip(),
                    ))
                synced += 1
            db.commit()
        finally:
            db.close()

        return SyncResult(connector=self.name, status="ok", items_synced=synced)
