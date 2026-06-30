from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from backend.db.database import init_db
from backend.scheduler import scheduler, setup_scheduler
from backend.api import (
    health,
    dashboard,
    messages,
    drafts,
    ai_chat,
    transport,
    journal,
    contacts,
    notes_vault,
    calendar,
    weather,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    setup_scheduler()
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(
    title="Grandscherbn",
    description="Philipps Personal Life OS",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(dashboard.router)
app.include_router(messages.router)
app.include_router(drafts.router)
app.include_router(ai_chat.router)
app.include_router(transport.router)
app.include_router(journal.router)
app.include_router(contacts.router)
app.include_router(notes_vault.router)
app.include_router(calendar.router)
app.include_router(weather.router)

# Statische Frontend-Dateien (nach pnpm build)
frontend_build = Path(__file__).parent.parent / "frontend" / "build"
if frontend_build.exists():
    app.mount("/", StaticFiles(directory=str(frontend_build), html=True), name="static")
