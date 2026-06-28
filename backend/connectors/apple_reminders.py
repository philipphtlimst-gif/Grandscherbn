import hashlib
from datetime import datetime
from backend.connectors.base import Connector, SyncResult
from backend.config import settings
from backend.db.database import SessionLocal
from backend.db.models import Reminder
from backend.utils.applescript import run


_FETCH_SCRIPT = """
set output to ""
tell application "Reminders"
    repeat with aList in lists
        set listName to name of aList
        set rems to reminders of aList
        repeat with rem in rems
            set remTitle to name of rem
            set remDone to completed of rem
            set remDue to ""
            try
                set remDue to due date of rem as string
            end try
            set remNotes to ""
            try
                set remNotes to body of rem
            end try
            set output to output & listName & "|||" & remTitle & "|||" & remDone & "|||" & remDue & "|||" & remNotes & "\\n"
        end repeat
    end repeat
end tell
return output
"""


class AppleRemindersConnector(Connector):
    name = "apple_reminders"

    def __init__(self):
        self.enabled = settings.enable_apple_reminders

    async def health_check(self) -> bool:
        try:
            run('tell application "Reminders" to return name of first list')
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
                if len(parts) < 5:
                    continue
                list_name, title, done_str, due_str, notes = parts[:5]
                is_done = done_str.strip().lower() == "true"
                due = None
                if due_str.strip():
                    try:
                        due = datetime.strptime(due_str.strip(), "%A, %d. %B %Y at %H:%M:%S")
                    except ValueError:
                        pass

                uid = hashlib.sha1(f"{list_name}{title}".encode()).hexdigest()
                existing = db.query(Reminder).filter(Reminder.uid == uid).first()
                if existing:
                    existing.is_completed = is_done
                    existing.due_date = due
                    existing.notes = notes.strip()
                    existing.synced_at = datetime.utcnow()
                else:
                    db.add(Reminder(
                        uid=uid,
                        title=title.strip(),
                        list_name=list_name.strip(),
                        due_date=due,
                        is_completed=is_done,
                        notes=notes.strip(),
                    ))
                synced += 1
            db.commit()
        finally:
            db.close()

        return SyncResult(connector=self.name, status="ok", items_synced=synced)
