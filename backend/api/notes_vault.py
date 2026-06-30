from pathlib import Path
from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from backend.config import settings
from backend.connectors.obsidian import ObsidianConnector

router = APIRouter(prefix="/api/vault", tags=["vault"])
_obs = ObsidianConnector()


@router.get("/files")
async def list_files(folder: str = ""):
    if not _obs.vault_path or not _obs.vault_path.exists():
        return {"error": "Obsidian-Vault nicht konfiguriert", "files": []}

    base = _obs.vault_path / folder if folder else _obs.vault_path
    if not base.exists():
        return {"files": []}

    files = []
    for p in sorted(base.iterdir()):
        if p.name.startswith("."):
            continue
        rel = str(p.relative_to(_obs.vault_path))
        files.append({
            "name": p.name,
            "path": rel,
            "is_dir": p.is_dir(),
            "size": p.stat().st_size if p.is_file() else 0,
        })
    return {"files": files, "folder": folder}


@router.get("/note")
async def get_note(path: str = Query(...)):
    note = _obs.get_note(path)
    if not note:
        raise HTTPException(status_code=404, detail="Notiz nicht gefunden")
    return note


class NoteWrite(BaseModel):
    path: str
    content: str
    metadata: dict = {}


@router.post("/note")
async def write_note(req: NoteWrite):
    if not _obs.vault_path:
        raise HTTPException(status_code=400, detail="Vault nicht konfiguriert")
    _obs.write_note(req.path, req.content, req.metadata)
    return {"ok": True, "path": req.path}


@router.post("/sync")
async def trigger_sync():
    result = await _obs.sync()
    return {"status": result.status, "items_synced": result.items_synced, "error": result.error}
