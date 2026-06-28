import json
import asyncio
from backend.connectors.base import Connector, SyncResult
from backend.config import settings
from backend.db.database import SessionLocal
from backend.db.models import Message
from datetime import datetime


class SignalConnector(Connector):
    name = "signal"

    def __init__(self):
        self.enabled = settings.enable_signal

    async def health_check(self) -> bool:
        if not self.enabled:
            return False
        try:
            proc = await asyncio.create_subprocess_exec(
                settings.signal_cli_path, "--version",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.wait()
            return proc.returncode == 0
        except Exception:
            return False

    async def sync(self) -> SyncResult:
        if not self.enabled:
            return self.disabled_result()
        # signal-cli receive --output=json
        try:
            proc = await asyncio.create_subprocess_exec(
                settings.signal_cli_path,
                "-u", settings.signal_phone_number,
                "receive", "--output=json", "--timeout=5",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=15)
        except Exception as e:
            return SyncResult(connector=self.name, status="error", error=str(e))

        synced = 0
        db = SessionLocal()
        try:
            for line in stdout.decode().strip().splitlines():
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                env = data.get("envelope", {})
                msg_data = env.get("dataMessage", {})
                body = msg_data.get("message", "")
                if not body:
                    continue
                sender = env.get("source", "")
                ts = datetime.utcfromtimestamp(env.get("timestamp", 0) / 1000)
                db.add(Message(
                    source="signal",
                    thread_id=sender,
                    sender=sender,
                    sender_name=env.get("sourceName", sender),
                    body=body,
                    timestamp=ts,
                ))
                synced += 1
            db.commit()
        finally:
            db.close()

        return SyncResult(connector=self.name, status="ok", items_synced=synced)

    async def send_message(self, recipient: str, body: str) -> dict:
        try:
            proc = await asyncio.create_subprocess_exec(
                settings.signal_cli_path,
                "-u", settings.signal_phone_number,
                "send", "-m", body, recipient,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await asyncio.wait_for(proc.communicate(), timeout=15)
            if proc.returncode != 0:
                return {"ok": False, "error": stderr.decode()}
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}
