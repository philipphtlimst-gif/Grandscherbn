from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from backend.db.database import get_db
from backend.db.models import Message, Draft
from datetime import datetime

router = APIRouter(prefix="/api/messages", tags=["messages"])


@router.get("")
async def list_messages(
    source: str | None = Query(None),
    unread_only: bool = False,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = db.query(Message)
    if source:
        q = q.filter(Message.source == source)
    if unread_only:
        q = q.filter(Message.is_read == False)  # noqa: E712
    total = q.count()
    messages = q.order_by(desc(Message.timestamp)).offset(offset).limit(limit).all()
    return {
        "total": total,
        "messages": [
            {
                "id": m.id,
                "source": m.source,
                "thread_id": m.thread_id,
                "sender": m.sender_name or m.sender,
                "body": m.body,
                "timestamp": m.timestamp.isoformat(),
                "is_read": m.is_read,
                "is_outgoing": m.is_outgoing,
            }
            for m in messages
        ],
    }


@router.post("/{message_id}/read")
async def mark_read(message_id: int, db: Session = Depends(get_db)):
    msg = db.query(Message).filter(Message.id == message_id).first()
    if msg:
        msg.is_read = True
        db.commit()
    return {"ok": True}


class DraftRequest(BaseModel):
    tone: str = "freundlich"


@router.post("/{message_id}/draft")
async def create_draft(message_id: int, req: DraftRequest, db: Session = Depends(get_db)):
    from backend.ai.llm import chat
    from backend.ai.prompts import DRAFT_REPLY

    msg = db.query(Message).filter(Message.id == message_id).first()
    if not msg:
        return {"error": "Nachricht nicht gefunden"}, 404

    prompt = DRAFT_REPLY.format(
        sender=msg.sender_name or msg.sender,
        source=msg.source,
        message=msg.body,
        tone=req.tone,
    )
    draft_body = await chat([
        {"role": "system", "content": "Du bist Philipps Assistent."},
        {"role": "user", "content": prompt},
    ])

    draft = Draft(
        message_id=msg.id,
        source=msg.source,
        thread_id=msg.thread_id,
        body=draft_body.strip(),
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return {"draft_id": draft.id, "body": draft.body}
