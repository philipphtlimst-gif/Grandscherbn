import hashlib
from pathlib import Path
import frontmatter
from backend.config import settings
from backend.connectors.base import Connector, SyncResult
from backend.ai.embeddings import upsert_chunks, delete_by_source


CHUNK_SIZE = 500   # Wörter pro Chunk
CHUNK_OVERLAP = 50


def _chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i : i + size])
        chunks.append(chunk)
        i += size - overlap
    return chunks


def _file_id(path: Path, chunk_idx: int) -> str:
    return hashlib.sha1(f"{path}:{chunk_idx}".encode()).hexdigest()


class ObsidianConnector(Connector):
    name = "obsidian"

    def __init__(self):
        self.enabled = settings.enable_obsidian
        self.vault_path = Path(settings.obsidian_vault_path) if settings.obsidian_vault_path else None

    async def health_check(self) -> bool:
        return bool(self.vault_path and self.vault_path.exists())

    async def sync(self) -> SyncResult:
        if not self.enabled:
            return self.disabled_result()
        if not await self.health_check():
            return SyncResult(
                connector=self.name,
                status="error",
                error=f"Vault-Pfad nicht gefunden: {self.vault_path}",
            )

        indexed = 0
        errors = []
        for md_file in self.vault_path.rglob("*.md"):
            try:
                post = frontmatter.load(str(md_file))
                title = post.metadata.get("title", md_file.stem)
                content = post.content.strip()
                if not content:
                    continue

                rel_path = str(md_file.relative_to(self.vault_path))
                delete_by_source(rel_path)

                chunks = _chunk_text(content)
                chunk_dicts = [
                    {
                        "id": _file_id(md_file, i),
                        "text": chunk,
                        "metadata": {
                            "source": rel_path,
                            "title": title,
                            "chunk": i,
                            "total_chunks": len(chunks),
                        },
                    }
                    for i, chunk in enumerate(chunks)
                ]
                upsert_chunks(chunk_dicts)
                indexed += 1
            except Exception as e:
                errors.append(f"{md_file.name}: {e}")

        return SyncResult(
            connector=self.name,
            status="ok" if not errors else "partial",
            items_synced=indexed,
            error="; ".join(errors[:5]),
        )

    def get_note(self, relative_path: str) -> dict | None:
        if not self.vault_path:
            return None
        path = self.vault_path / relative_path
        if not path.exists():
            return None
        post = frontmatter.load(str(path))
        return {"path": relative_path, "title": post.metadata.get("title", path.stem), "content": post.content, "metadata": post.metadata}

    def write_note(self, relative_path: str, content: str, metadata: dict | None = None) -> None:
        if not self.vault_path:
            raise ValueError("Vault-Pfad nicht konfiguriert")
        path = self.vault_path / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        post = frontmatter.Post(content, **(metadata or {}))
        path.write_text(frontmatter.dumps(post), encoding="utf-8")
