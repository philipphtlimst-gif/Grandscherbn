import imaplib
import email
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
from backend.connectors.base import Connector, SyncResult
from backend.config import settings
from backend.db.database import SessionLocal
from backend.db.models import Message


class EmailConnector(Connector):
    name = "email"

    def __init__(self):
        self.enabled = settings.enable_email

    async def health_check(self) -> bool:
        if not self.enabled or not settings.email_username:
            return False
        try:
            imap = imaplib.IMAP4_SSL(settings.email_imap_host, settings.email_imap_port)
            imap.login(settings.email_username, settings.email_app_password)
            imap.logout()
            return True
        except Exception:
            return False

    async def sync(self) -> SyncResult:
        if not self.enabled:
            return self.disabled_result()
        try:
            imap = imaplib.IMAP4_SSL(settings.email_imap_host, settings.email_imap_port)
            imap.login(settings.email_username, settings.email_app_password)
            imap.select("INBOX")
            _, uids = imap.search(None, "UNSEEN")
            synced = 0
            db = SessionLocal()
            try:
                for uid in uids[0].split():
                    _, data = imap.fetch(uid, "(RFC822)")
                    msg = email.message_from_bytes(data[0][1])
                    subject = msg.get("Subject", "(kein Betreff)")
                    sender = msg.get("From", "")
                    date_str = msg.get("Date", "")
                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode("utf-8", errors="replace")
                                break
                    else:
                        body = msg.get_payload(decode=True).decode("utf-8", errors="replace")

                    try:
                        ts = email.utils.parsedate_to_datetime(date_str)
                    except Exception:
                        ts = datetime.utcnow()

                    db.add(Message(
                        source="email",
                        thread_id=msg.get("Message-ID", uid.decode()),
                        sender=sender,
                        sender_name=sender.split("<")[0].strip().strip('"'),
                        body=f"Betreff: {subject}\n\n{body[:2000]}",
                        timestamp=ts,
                    ))
                    synced += 1
                db.commit()
            finally:
                db.close()
            imap.logout()
            return SyncResult(connector=self.name, status="ok", items_synced=synced)
        except Exception as e:
            return SyncResult(connector=self.name, status="error", error=str(e))

    async def send_reply(self, thread_id: str, body: str) -> dict:
        try:
            msg = MIMEText(body, "plain", "utf-8")
            msg["From"] = settings.email_username
            msg["To"] = thread_id
            msg["Subject"] = "Re:"
            with smtplib.SMTP(settings.email_smtp_host, settings.email_smtp_port) as smtp:
                smtp.starttls()
                smtp.login(settings.email_username, settings.email_app_password)
                smtp.send_message(msg)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}
