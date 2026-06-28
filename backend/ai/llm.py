from typing import AsyncIterator
import ollama
from backend.config import settings


_client = ollama.AsyncClient(host=settings.ollama_base_url)


async def chat_stream(messages: list[dict]) -> AsyncIterator[str]:
    """Stream a chat response token by token."""
    stream = await _client.chat(
        model=settings.ollama_chat_model,
        messages=messages,
        stream=True,
    )
    async for chunk in stream:
        token = chunk["message"]["content"]
        if token:
            yield token


async def chat(messages: list[dict]) -> str:
    """Non-streaming chat, returns full response."""
    response = await _client.chat(
        model=settings.ollama_chat_model,
        messages=messages,
        stream=False,
    )
    return response["message"]["content"]


async def is_available() -> bool:
    try:
        await _client.list()
        return True
    except Exception:
        return False
