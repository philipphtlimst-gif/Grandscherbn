"""
WhatsApp-Connector via whatsapp-web.py (inoffiziell).
Wird nur aktiviert wenn ENABLE_WHATSAPP=true.
HINWEIS: Meta's ToS verbietet automatisierte Zugriffe. Philipp hat dieses Risiko akzeptiert.
         Draft-first Prinzip ist immer aktiv — kein automatisches Senden.
"""
from backend.connectors.base import Connector, SyncResult
from backend.config import settings


class WhatsAppConnector(Connector):
    name = "whatsapp"

    def __init__(self):
        self.enabled = settings.enable_whatsapp
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from whatsapp_web_py import WhatsApp
                self._client = WhatsApp()
            except ImportError:
                raise RuntimeError(
                    "whatsapp-web.py nicht installiert. "
                    "Installiere es mit: pip install whatsapp-web.py"
                )
        return self._client

    async def health_check(self) -> bool:
        if not self.enabled:
            return False
        try:
            self._get_client()
            return True
        except Exception:
            return False

    async def sync(self) -> SyncResult:
        if not self.enabled:
            return self.disabled_result()
        # WhatsApp-Nachrichten werden über einen laufenden Client-Loop empfangen.
        # Dieser Connector ist ein Stub — die vollständige Integration erfordert
        # einen persistenten WhatsApp-Web-Session-Manager.
        return SyncResult(
            connector=self.name,
            status="ok",
            items_synced=0,
            error="WhatsApp Sync läuft über separaten Session-Manager (Phase 7)",
        )

    async def send_message(self, chat_id: str, body: str) -> dict:
        if not self.enabled:
            return {"ok": False, "error": "WhatsApp nicht aktiviert"}
        try:
            client = self._get_client()
            client.send_message(chat_id, body)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}
