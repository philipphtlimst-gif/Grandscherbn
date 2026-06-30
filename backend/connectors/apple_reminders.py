from datetime import datetime, date, timezone
import caldav
from backend.connectors.base import Connector, SyncResult
from backend.config import settings
from backend.db.database import SessionLocal
from backend.db.models import Reminder

ICLOUD_CALDAV_URL = "https://caldav.icloud.com/"


class AppleRemindersConnector(Connector):
    name = "apple_reminders"

    def __init__(self):
        self.enabled = settings.enable_apple_reminders and bool(settings.icloud_username)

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

        db = SessionLocal()
        synced = 0
        try:
            for cal in calendars:
                try:
                    todos = cal.todos()
                except Exception:
                    continue

                if not todos:
                    continue

                list_name = cal.name or "Erinnerungen"

                for todo in todos:
                    try:
                        vtodo = todo.vobject_instance.vtodo
                        uid = str(vtodo.uid.value)
                        title = str(vtodo.summary.value) if hasattr(vtodo, "summary") else "Kein Titel"

                        is_done = False
                        if hasattr(vtodo, "status"):
                            is_done = str(vtodo.status.value).upper() == "COMPLETED"

                        due: datetime | None = None
                        if hasattr(vtodo, "due"):
                            due_val = vtodo.due.value
                            if isinstance(due_val, date) and not isinstance(due_val, datetime):
                                due = datetime.combine(due_val, datetime.min.time())
                            elif isinstance(due_val, datetime):
                                due = due_val.replace(tzinfo=None) if due_val.tzinfo else due_val

                        notes = str(vtodo.description.value) if hasattr(vtodo, "description") else ""

                        existing = db.query(Reminder).filter(Reminder.uid == uid).first()
                        if existing:
                            existing.is_completed = is_done
                            existing.due_date = due
                            existing.notes = notes
                            existing.synced_at = datetime.utcnow()
                        else:
                            db.add(Reminder(
                                uid=uid,
                                title=title,
                                list_name=list_name,
                                due_date=due,
                                is_completed=is_done,
                                notes=notes,
                            ))
                        synced += 1
                    except Exception:
                        continue

            db.commit()
        finally:
            db.close()

        return SyncResult(connector=self.name, status="ok", items_synced=synced)
