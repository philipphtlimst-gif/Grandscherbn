from backend.connectors.base import Connector, SyncResult
from backend.config import settings
from backend.utils.applescript import run

_FETCH_SCRIPT = """
set output to ""
tell application "Notes"
    repeat with aFolder in folders
        set folderName to name of aFolder
        repeat with aNote in notes of aFolder
            set noteTitle to name of aNote
            set noteBody to plaintext of aNote
            -- Kürzen auf 2000 Zeichen
            if (length of noteBody) > 2000 then
                set noteBody to text 1 thru 2000 of noteBody
            end if
            set noteModified to modification date of aNote as string
            set output to output & folderName & "|||" & noteTitle & "|||" & noteBody & "|||" & noteModified & "\\n---NOTE---\\n"
        end repeat
    end repeat
end tell
return output
"""


class AppleNotesConnector(Connector):
    name = "apple_notes"

    def __init__(self):
        self.enabled = settings.enable_apple_notes

    async def health_check(self) -> bool:
        try:
            run('tell application "Notes" to return count of notes')
            return True
        except Exception:
            return False

    async def sync(self) -> SyncResult:
        """Indexiert Apple Notes in ChromaDB neben Obsidian-Notizen."""
        if not self.enabled:
            return self.disabled_result()
        try:
            raw = run(_FETCH_SCRIPT)
        except Exception as e:
            return SyncResult(connector=self.name, status="error", error=str(e))

        from backend.ai.embeddings import upsert_chunks, delete_by_source
        import hashlib

        notes = raw.strip().split("---NOTE---")
        synced = 0
        for note_raw in notes:
            note_raw = note_raw.strip()
            if not note_raw:
                continue
            parts = note_raw.split("|||")
            if len(parts) < 3:
                continue
            folder, title, body = parts[0], parts[1], parts[2]
            body = body.strip()
            if not body:
                continue

            source_id = f"apple_notes:{folder}/{title}"
            delete_by_source(source_id)

            # In Chunks aufteilen (einfach: max 500 Wörter)
            words = body.split()
            chunk = " ".join(words[:500])
            uid = hashlib.sha1(f"{folder}{title}".encode()).hexdigest()
            upsert_chunks([{
                "id": uid,
                "text": chunk,
                "metadata": {
                    "source": source_id,
                    "title": title,
                    "folder": folder,
                    "type": "apple_note",
                },
            }])
            synced += 1

        return SyncResult(connector=self.name, status="ok", items_synced=synced)
