from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from backend.ai import rag

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    message: str
    use_vault: bool = True


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    async def generate():
        async for token in rag.answer_stream(req.message):
            yield token

    return StreamingResponse(generate(), media_type="text/plain")


@router.post("/chat")
async def chat(req: ChatRequest):
    answer = await rag.answer(req.message)
    return {"answer": answer}
