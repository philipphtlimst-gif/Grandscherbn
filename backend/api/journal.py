from datetime import date, datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.db.database import get_db
from backend.db.models import JournalEntry

router = APIRouter(prefix="/api/journal", tags=["journal"])


class JournalInput(BaseModel):
    good: str
    difficult: str
    tomorrow: str


@router.post("")
async def save_journal(req: JournalInput, db: Session = Depends(get_db)):
    today = date.today().isoformat()

    existing = db.query(JournalEntry).filter(JournalEntry.date == today).first()
    if existing:
        existing.good = req.good
        existing.difficult = req.difficult
        existing.tomorrow = req.tomorrow
    else:
        existing = JournalEntry(
            date=today,
            good=req.good,
            difficult=req.difficult,
            tomorrow=req.tomorrow,
        )
        db.add(existing)
    db.commit()
    db.refresh(existing)

    # In Obsidian schreiben
    obsidian_path = await _write_to_obsidian(today, req)
    if obsidian_path:
        existing.obsidian_path = obsidian_path
        db.commit()

    return {"ok": True, "date": today, "obsidian_path": obsidian_path}


@router.get("")
async def list_journal(limit: int = 30, db: Session = Depends(get_db)):
    entries = db.query(JournalEntry).order_by(JournalEntry.date.desc()).limit(limit).all()
    return [
        {
            "date": e.date,
            "good": e.good,
            "difficult": e.difficult,
            "tomorrow": e.tomorrow,
            "obsidian_path": e.obsidian_path,
        }
        for e in entries
    ]


@router.get("/today")
async def today_entry(db: Session = Depends(get_db)):
    today = date.today().isoformat()
    entry = db.query(JournalEntry).filter(JournalEntry.date == today).first()
    if not entry:
        return None
    return {
        "date": entry.date,
        "good": entry.good,
        "difficult": entry.difficult,
        "tomorrow": entry.tomorrow,
    }


async def _write_to_obsidian(today_str: str, req: JournalInput) -> str:
    from backend.config import settings
    from backend.connectors.obsidian import ObsidianConnector
    from pathlib import Path

    if not settings.enable_obsidian:
        return ""

    obs = ObsidianConnector()
    if not obs.vault_path or not obs.vault_path.exists():
        return ""

    path = f"Daily/{today_str}.md"
    evening_section = f"""
## Abend-Journal

**Was war heute gut?**
{req.good}

**Was war schwierig?**
{req.difficult}

**Was ist morgen wichtig?**
{req.tomorrow}
"""
    existing = obs.get_note(path)
    if existing:
        content = existing["content"] + "\n" + evening_section
    else:
        content = evening_section

    obs.write_note(path, content, {"date": today_str, "type": "daily"})
    return path
