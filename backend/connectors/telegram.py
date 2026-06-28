from backend.connectors.base import Connector, SyncResult
from backend.config import settings


class TelegramConnector(Connector):
    name = "telegram"

    def __init__(self):
        self.enabled = settings.enable_telegram

    async def health_check(self) -> bool:
        if not self.enabled or not settings.telegram_bot_token:
            return False
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                r = await client.get(
                    f"https://api.telegram.org/bot{settings.telegram_bot_token}/getMe",
                    timeout=5,
                )
                return r.status_code == 200
        except Exception:
            return False

    async def sync(self) -> SyncResult:
        if not self.enabled:
            return self.disabled_result()
        # Nachrichten kommen über Webhook oder Polling — Sync hier ist ein Stub
        return SyncResult(connector=self.name, status="ok", items_synced=0)

    async def send_message(self, chat_id: str, text: str) -> dict:
        import httpx
        async with httpx.AsyncClient() as client:
            r = await client.post(
                f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
                json={"chat_id": chat_id, "text": text},
                timeout=10,
            )
            data = r.json()
            return {"ok": data.get("ok", False), "error": data.get("description", "")}
