from typing import AsyncIterator
from backend.ai import embeddings as emb
from backend.ai import llm
from backend.ai.prompts import SYSTEM_RAG, SYSTEM_BASE


async def answer_stream(question: str, n_context: int = 5) -> AsyncIterator[str]:
    """RAG: retrieve relevant vault chunks, then stream an answer."""
    chunks = emb.query(question, n_results=n_context)
    context = "\n\n---\n\n".join(
        f"[{c['metadata'].get('title', 'Notiz')}]\n{c['text']}" for c in chunks
    )
    system = SYSTEM_RAG.format(context=context) if context else SYSTEM_BASE
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": question},
    ]
    async for token in llm.chat_stream(messages):
        yield token


async def answer(question: str, n_context: int = 5) -> str:
    tokens = []
    async for token in answer_stream(question, n_context):
        tokens.append(token)
    return "".join(tokens)
