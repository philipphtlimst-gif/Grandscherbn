import chromadb
from chromadb.utils.embedding_functions import OllamaEmbeddingFunction
from backend.config import settings

settings.chroma_path.mkdir(parents=True, exist_ok=True)

_chroma = chromadb.PersistentClient(path=str(settings.chroma_path))

_embed_fn = OllamaEmbeddingFunction(
    url=f"{settings.ollama_base_url}/api/embeddings",
    model_name=settings.ollama_embed_model,
)

vault_collection = _chroma.get_or_create_collection(
    name="obsidian_vault",
    embedding_function=_embed_fn,
    metadata={"hnsw:space": "cosine"},
)


def upsert_chunks(chunks: list[dict]) -> None:
    """chunks: list of {id, text, metadata}"""
    if not chunks:
        return
    vault_collection.upsert(
        ids=[c["id"] for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[c.get("metadata", {}) for c in chunks],
    )


def delete_by_source(source_path: str) -> None:
    vault_collection.delete(where={"source": source_path})


def query(text: str, n_results: int = 5) -> list[dict]:
    results = vault_collection.query(
        query_texts=[text],
        n_results=n_results,
        include=["documents", "metadatas", "distances"],
    )
    items = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        items.append({"text": doc, "metadata": meta, "distance": dist})
    return items
