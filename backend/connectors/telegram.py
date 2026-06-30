from datetime import datetime
from backend.connectors.base import Connector, SyncResult
from backend.config import settings


class TelegramConnector(Connector):
    name = "telegram"

    def __init__(self):
        self.enabled = settings.enable_telegram
        self._offset: int = 0  # für getUpdates Long-Polling

    def _base_url(self) -> str:
        return f"https://api.telegram.org/bot{settings.telegram_bot_token}"

    async def health_check(self) -> bool:
        if not self.enabled or not settings.telegram_bot_token:
            return False
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                r = await client.get(f"{self._base_url()}/getMe", timeout=5)
                return r.status_code == 200
        except Exception:
            return False

    async def sync(self) -> SyncResult:
        """Holt neue Nachrichten via getUpdates (Long-Polling)."""
        if not self.enabled or not settings.telegram_bot_token:
            return self.disabled_result()
        try:
            import httpx
            from backend.db.database import SessionLocal
            from backend.db.models import Message
            from backend.api.contacts import upsert_contact_from_message

            async with httpx.AsyncClient(timeout=35) as client:
                r = await client.get(
                    f"{self._base_url()}/getUpdates",
                    params={"offset": self._offset, "timeout": 30, "allowed_updates": ["message"]},
                )
                data = r.json()

            if not data.get("ok"):
                return SyncResult(connector=self.name, status="error", error=str(data))

            updates = data.get("result", [])
            synced = 0
            db = SessionLocal()
            try:
                for update in updates:
                    self._offset = update["update_id"] + 1
                    msg = update.get("message", {})
                    text = msg.get("text", "")
                    if not text:
                        continue
                    sender_id = str(msg.get("from", {}).get("id", ""))
                    first = msg.get("from", {}).get("first_name", "")
                    last = msg.get("from", {}).get("last_name", "")
                    sender_name = f"{first} {last}".strip()
                    chat_id = str(msg.get("chat", {}).get("id", ""))
                    ts = datetime.utcfromtimestamp(msg.get("date", 0))

                    db.add(Message(
                        source="telegram",
                        thread_id=chat_id,
                        sender=sender_id,
                        sender_name=sender_name,
                        body=text,
                        timestamp=ts,
                    ))
                    await upsert_contact_from_message(db, sender_id, sender_name, ts)
                    synced += 1
                db.commit()
            finally:
                db.close()

            return SyncResult(connector=self.name, status="ok", items_synced=synced)
        except Exception as e:
            return SyncResult(connector=self.name, status="error", error=str(e))

    async def send_message(self, chat_id: str, text: str) -> dict:
        import httpx
        async with httpx.AsyncClient() as client:
            r = await client.post(
                f"{self._base_url()}/sendMessage",
                json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
                timeout=10,
            )
            data = r.json()
            return {"ok": data.get("ok", False), "error": data.get("description", "")}
