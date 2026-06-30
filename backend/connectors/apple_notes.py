from backend.connectors.base import Connector, SyncResult


class AppleNotesConnector(Connector):
    """Apple Notes hat keine offizielle API für Windows — dauerhaft deaktiviert."""
    name = "apple_notes"

    def __init__(self):
        self.enabled = False

    async def health_check(self) -> bool:
        return False

    async def sync(self) -> SyncResult:
        return self.disabled_result()
