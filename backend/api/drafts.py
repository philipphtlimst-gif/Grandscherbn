from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
from backend.db.database import get_db
from backend.db.models import Draft

router = APIRouter(prefix="/api/drafts", tags=["drafts"])


@router.get("")
async def list_drafts(db: Session = Depends(get_db)):
    drafts = db.query(Draft).filter(Draft.status == "draft").order_by(Draft.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "source": d.source,
            "thread_id": d.thread_id,
            "body": d.body,
            "created_at": d.created_at.isoformat(),
        }
        for d in drafts
    ]


class UpdateDraft(BaseModel):
    body: str


@router.patch("/{draft_id}")
async def update_draft(draft_id: int, req: UpdateDraft, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == draft_id).first()
    if not draft:
        return {"error": "Entwurf nicht gefunden"}
    draft.body = req.body
    db.commit()
    return {"ok": True}


@router.post("/{draft_id}/send")
async def send_draft(draft_id: int, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == draft_id).first()
    if not draft:
        return {"error": "Entwurf nicht gefunden"}

    result = await _dispatch_send(draft.source, draft.thread_id, draft.body)

    if result["ok"]:
        draft.status = "sent"
        draft.sent_at = datetime.utcnow()
        db.commit()

    return result


@router.delete("/{draft_id}")
async def discard_draft(draft_id: int, db: Session = Depends(get_db)):
    draft = db.query(Draft).filter(Draft.id == draft_id).first()
    if draft:
        draft.status = "discarded"
        db.commit()
    return {"ok": True}


async def _dispatch_send(source: str, thread_id: str, body: str) -> dict:
    from backend.config import settings

    if source == "telegram" and settings.enable_telegram:
        from backend.connectors.telegram import TelegramConnector
        conn = TelegramConnector()
        return await conn.send_message(thread_id, body)

    if source == "email" and settings.enable_email:
        from backend.connectors.email import EmailConnector
        conn = EmailConnector()
        return await conn.send_reply(thread_id, body)

    if source == "signal" and settings.enable_signal:
        from backend.connectors.signal import SignalConnector
        conn = SignalConnector()
        return await conn.send_message(thread_id, body)

    if source == "whatsapp" and settings.enable_whatsapp:
        from backend.connectors.whatsapp import WhatsAppConnector
        conn = WhatsAppConnector()
        return await conn.send_message(thread_id, body)

    return {"ok": False, "error": f"Connector '{source}' nicht aktiviert"}
