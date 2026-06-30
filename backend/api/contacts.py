import json
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from pydantic import BaseModel
from backend.db.database import get_db
from backend.db.models import Contact, Message

router = APIRouter(prefix="/api/contacts", tags=["contacts"])


@router.get("")
async def list_contacts(db: Session = Depends(get_db)):
    contacts = db.query(Contact).order_by(desc(Contact.last_contact)).all()
    now = datetime.utcnow()
    result = []
    for c in contacts:
        days_since = None
        if c.last_contact:
            days_since = (now - c.last_contact).days
        result.append({
            "id": c.id,
            "name": c.name,
            "identifier": c.identifier,
            "last_contact": c.last_contact.isoformat() if c.last_contact else None,
            "days_since": days_since,
            "stale": days_since is not None and days_since > 21,
            "topics": json.loads(c.topics) if c.topics else [],
            "notes": c.notes,
        })
    return result


@router.get("/stale")
async def stale_contacts(days: int = 21, db: Session = Depends(get_db)):
    cutoff = datetime.utcnow() - timedelta(days=days)
    contacts = db.query(Contact).filter(
        Contact.last_contact < cutoff
    ).order_by(Contact.last_contact).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "last_contact": c.last_contact.isoformat() if c.last_contact else None,
            "days_since": (datetime.utcnow() - c.last_contact).days if c.last_contact else None,
        }
        for c in contacts
    ]


class ContactNote(BaseModel):
    notes: str


@router.patch("/{contact_id}/notes")
async def update_notes(contact_id: int, req: ContactNote, db: Session = Depends(get_db)):
    contact = db.query(Contact).filter(Contact.id == contact_id).first()
    if not contact:
        return {"error": "Kontakt nicht gefunden"}
    contact.notes = req.notes
    db.commit()
    return {"ok": True}


async def upsert_contact_from_message(db: Session, sender: str, sender_name: str, timestamp: datetime):
    """Wird nach jedem Nachrichten-Sync aufgerufen, um Kontakte aktuell zu halten."""
    identifier = sender.strip()
    if not identifier:
        return

    existing = db.query(Contact).filter(Contact.identifier == identifier).first()
    if existing:
        if not existing.last_contact or timestamp > existing.last_contact:
            existing.last_contact = timestamp
            existing.updated_at = datetime.utcnow()
        if sender_name and sender_name != identifier:
            existing.name = sender_name
    else:
        db.add(Contact(
            name=sender_name or identifier,
            identifier=identifier,
            last_contact=timestamp,
            topics="[]",
        ))
    db.commit()
