from fastapi import APIRouter
from backend.ai.llm import is_available as ollama_ok
from backend.config import settings

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health():
    return {
        "status": "ok",
        "ollama": await ollama_ok(),
        "model": settings.ollama_chat_model,
    }


@router.get("/config")
async def get_config():
    return {
        "features": {
            "obsidian": settings.enable_obsidian,
            "apple_calendar": settings.enable_apple_calendar,
            "apple_reminders": settings.enable_apple_reminders,
            "apple_notes": settings.enable_apple_notes,
            "apple_music": settings.enable_apple_music,
            "email": settings.enable_email,
            "telegram": settings.enable_telegram,
            "signal": settings.enable_signal,
            "whatsapp": settings.enable_whatsapp,
            "transport": settings.enable_transport,
            "weather": settings.enable_weather,
            "daily_briefing": settings.enable_daily_briefing,
            "weekly_review": settings.enable_weekly_review,
            "journal": settings.enable_journal,
            "contacts": settings.enable_contacts,
        },
        "home_city": settings.home_city,
        "chat_model": settings.ollama_chat_model,
    }
