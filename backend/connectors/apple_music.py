from backend.connectors.base import Connector, SyncResult
from backend.config import settings
from backend.utils.applescript import run

_LIKED_SCRIPT = """
set output to ""
tell application "Music"
    set lovedTracks to (every track of library playlist 1 whose loved is true)
    repeat with t in lovedTracks
        set trackName to name of t
        set artistName to artist of t
        set albumName to album of t
        set output to output & trackName & "|||" & artistName & "|||" & albumName & "\\n"
    end repeat
end tell
return output
"""

_RECENT_SCRIPT = """
set output to ""
tell application "Music"
    set recentItems to (every track of playlist "Zuletzt gespielt" of library playlist 1)
    set i to 0
    repeat with t in recentItems
        if i >= 20 then exit repeat
        set trackName to name of t
        set artistName to artist of t
        set output to output & trackName & "|||" & artistName & "\\n"
        set i to i + 1
    end repeat
end tell
return output
"""


class AppleMusicConnector(Connector):
    name = "apple_music"

    def __init__(self):
        self.enabled = settings.enable_apple_music

    async def health_check(self) -> bool:
        try:
            run('tell application "Music" to return name of current track')
            return True
        except Exception:
            return False

    async def sync(self) -> SyncResult:
        if not self.enabled:
            return self.disabled_result()
        # Musik-Daten werden als Kontext für den KI-Assistenten gespeichert
        try:
            liked = self.get_liked_tracks()
            return SyncResult(connector=self.name, status="ok", items_synced=len(liked))
        except Exception as e:
            return SyncResult(connector=self.name, status="error", error=str(e))

    def get_liked_tracks(self) -> list[dict]:
        try:
            raw = run(_LIKED_SCRIPT)
        except Exception:
            return []
        tracks = []
        for line in raw.strip().splitlines():
            parts = line.split("|||")
            if len(parts) >= 2:
                tracks.append({
                    "title": parts[0].strip(),
                    "artist": parts[1].strip(),
                    "album": parts[2].strip() if len(parts) > 2 else "",
                })
        return tracks

    def get_context_string(self) -> str:
        """Gibt einen kurzen Kontext-String für den KI-Assistenten zurück."""
        tracks = self.get_liked_tracks()
        if not tracks:
            return ""
        artists = list({t["artist"] for t in tracks if t["artist"]})[:10]
        return f"Philipps Lieblingsmusik-Künstler: {', '.join(artists)}"
