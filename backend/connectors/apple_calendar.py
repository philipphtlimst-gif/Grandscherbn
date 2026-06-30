import uuid
import hashlib
from datetime import datetime, date, timedelta, timezone
import caldav
import vobject
from backend.connectors.base import Connector, SyncResult
from backend.config import settings
from backend.db.database import SessionLocal
from backend.db.models import CalendarEvent

ICLOUD_CALDAV_URL = "https://caldav.icloud.com/"


class AppleCalendarConnector(Connector):
    name = "apple_calendar"

    def __init__(self):
        self.enabled = settings.enable_apple_calendar and bool(settings.icloud_username)

    def _get_client(self) -> caldav.DAVClient:
        return caldav.DAVClient(
            url=ICLOUD_CALDAV_URL,
            username=settings.icloud_username,
            password=settings.icloud_app_password,
        )

    async def health_check(self) -> bool:
        if not settings.icloud_username:
            return False
        try:
            self._get_client().principal()
            return True
        except Exception:
            return False

    async def sync(self) -> SyncResult:
        if not self.enabled:
            return self.disabled_result()

        try:
            principal = self._get_client().principal()
            calendars = principal.calendars()
        except Exception as e:
            return SyncResult(connector=self.name, status="error", error=str(e))

        start = datetime.now(timezone.utc) - timedelta(days=1)
        end = datetime.now(timezone.utc) + timedelta(days=30)

        db = SessionLocal()
        synced = 0
        try:
            for cal in calendars:
                cal_name = cal.name or "Unbekannt"
                try:
                    events = cal.search(start=start, end=end, event=True, expand=True)
                except Exception:
                    continue

                for event in events:
                    try:
                        vevent = event.vobject_instance.vevent
                        uid = str(vevent.uid.value)
                        title = str(vevent.summary.value) if hasattr(vevent, "summary") else "Kein Titel"
                        start_val = vevent.dtstart.value
                        end_val = vevent.dtend.value if hasattr(vevent, "dtend") else start_val

                        is_all_day = isinstance(start_val, date) and not isinstance(start_val, datetime)
                        if is_all_day:
                            start_dt = datetime.combine(start_val, datetime.min.time())
                            end_dt = datetime.combine(end_val, datetime.min.time()) if isinstance(end_val, date) else end_val
                        else:
                            start_dt = start_val.replace(tzinfo=None) if getattr(start_val, "tzinfo", None) else start_val
                            end_dt = end_val.replace(tzinfo=None) if getattr(end_val, "tzinfo", None) else end_val

                        location = str(vevent.location.value) if hasattr(vevent, "location") else ""
                        notes = str(vevent.description.value) if hasattr(vevent, "description") else ""

                        existing = db.query(CalendarEvent).filter(CalendarEvent.uid == uid).first()
                        if existing:
                            existing.title = title
                            existing.calendar_name = cal_name
                            existing.start_time = start_dt
                            existing.end_time = end_dt
                            existing.location = location
                            existing.notes = notes
                            existing.is_all_day = is_all_day
                            existing.synced_at = datetime.utcnow()
                        else:
                            db.add(CalendarEvent(
                                uid=uid,
                                title=title,
                                calendar_name=cal_name,
                                start_time=start_dt,
                                end_time=end_dt,
                                location=location,
                                notes=notes,
                                is_all_day=is_all_day,
                            ))
                        synced += 1
                    except Exception:
                        continue

            db.commit()
        finally:
            db.close()

        return SyncResult(connector=self.name, status="ok", items_synced=synced)

    def add_event(
        self,
        title: str,
        start: datetime,
        end: datetime,
        calendar_name: str = "Privat",
        location: str = "",
        notes: str = "",
    ) -> bool:
        """Erstellt einen Termin via iCloud CalDAV."""
        try:
            principal = self._get_client().principal()
            calendars = principal.calendars()

            target = next((c for c in calendars if c.name == calendar_name), None)
            if not target and calendars:
                target = calendars[0]
            if not target:
                return False

            cal_obj = vobject.iCalendar()
            vevent = cal_obj.add("vevent")
            vevent.add("uid").value = str(uuid.uuid4())
            vevent.add("summary").value = title
            vevent.add("dtstart").value = start
            vevent.add("dtend").value = end
            if location:
                vevent.add("location").value = location
            if notes:
                vevent.add("description").value = notes

            target.add_event(cal_obj.serialize())
            return True
        except Exception:
            return False
