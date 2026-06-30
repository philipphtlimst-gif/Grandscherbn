from backend.connectors.base import Connector, SyncResult


class AppleMusicConnector(Connector):
    """Apple Music hat keine offizielle Windows-API — dauerhaft deaktiviert."""
    name = "apple_music"

    def __init__(self):
        self.enabled = False

    async def health_check(self) -> bool:
        return False

    async def sync(self) -> SyncResult:
        return self.disabled_result()

    def get_liked_tracks(self) -> list[dict]:
        return []

    def get_context_string(self) -> str:
        return ""
