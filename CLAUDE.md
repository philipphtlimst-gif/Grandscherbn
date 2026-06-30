# Grandscherbn — Philipps Personal Life OS

Lokal laufende Web-App die alle persönlichen Daten und Kommunikationskanäle zentralisiert.
Kein Cloud-Zwang, keine bezahlten API-Keys, läuft auf Windows. iPhone bleibt in Verwendung.

**Platform:** Windows PC + iPhone. Kein macOS, kein AppleScript.
Apple Kalender & Erinnerungen werden via **iCloud CalDAV** synchronisiert (funktioniert auf Windows).
Apple Notes & Apple Music sind deaktiviert (keine offizielle Windows-API).

## Stack

- **Backend**: Python 3.11 + FastAPI + SQLite (SQLAlchemy) + ChromaDB + Ollama
- **Frontend**: SvelteKit + Tailwind CSS
- **KI**: Ollama `mistral:7b` (Chat) + `nomic-embed-text` (Embeddings für RAG)
- **Scheduler**: APScheduler (in FastAPI-Prozess embedded)

## Setup (Windows)

Voraussetzungen: Python 3.11+, Node.js 20+, [uv](https://github.com/astral-sh/uv), [pnpm](https://pnpm.io), [Ollama für Windows](https://ollama.com)

```bash
# Im Projektverzeichnis (Git Bash / PowerShell):
uv sync                     # Python-Abhängigkeiten installieren
cp .env.example .env        # .env erstellen
# .env anpassen: OBSIDIAN_VAULT_PATH, ICLOUD_USERNAME, ICLOUD_APP_PASSWORD etc.

cd frontend && pnpm install && cd ..

# Ollama-Modelle laden (~4.4 GB):
ollama pull mistral:7b
ollama pull nomic-embed-text

# Starten (zwei Terminals):
uv run uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
cd frontend && pnpm dev
```

Dashboard: http://localhost:5173

### iCloud CalDAV einrichten
1. Apple ID öffnen: https://appleid.apple.com → Anmeldung und Sicherheit → App-spezifische Passwörter
2. Neues App-Passwort erstellen (z.B. "Grandscherbn")
3. In `.env` eintragen: `ICLOUD_USERNAME=deine@icloud.com` und `ICLOUD_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx`
4. `ENABLE_APPLE_CALENDAR=true` und `ENABLE_APPLE_REMINDERS=true` setzen

## Projektstruktur

```
backend/
  main.py              # FastAPI App + Router-Registrierung
  config.py            # Alle Settings (aus .env via pydantic-settings)
  scheduler.py         # APScheduler: Sync-Jobs, Briefing, Review, Journal
  ai/
    llm.py             # Ollama-Client (chat_stream, chat)
    embeddings.py      # ChromaDB + nomic-embed-text
    rag.py             # RAG-Pipeline (query ChromaDB → Ollama)
    prompts.py         # Prompt-Templates (Briefing, Review, Draft)
  connectors/          # Je ein File pro Integration
    base.py            # Abstrakte Connector-Klasse (sync, health_check)
    obsidian.py        # Vault-Watcher + Markdown-Parser + ChromaDB-Index
    apple_calendar.py  # iCloud CalDAV → CalendarEvent in SQLite
    apple_reminders.py # iCloud CalDAV VTODO → Reminder in SQLite
    apple_notes.py     # Stub — deaktiviert (keine offizielle Windows-API)
    apple_music.py     # Stub — deaktiviert (keine offizielle Windows-API)
    email.py           # IMAP (lesen) + SMTP (senden)
    telegram.py        # Bot API getUpdates Long-Polling
    signal.py          # signal-cli JSON-RPC
    whatsapp.py        # whatsapp-web.py (Stub, Phase 7)
    transport.py       # ÖBB via pyHafas + OSRM Motorrad-Routing
    weather.py         # OpenWeatherMap + Motorrad-Empfehlung
  api/
    health.py          # GET /api/health, /api/config
    dashboard.py       # GET /api/dashboard (Tagesübersicht)
    ai_chat.py         # POST /api/chat + /api/chat/stream
    messages.py        # GET /api/messages, POST /{id}/draft, /{id}/read
    drafts.py          # GET/PATCH /api/drafts, POST /{id}/send
    calendar.py        # GET/POST /api/calendar + /sync
    notes_vault.py     # GET /api/vault/files, /vault/note, POST /vault/sync
    journal.py         # GET/POST /api/journal, /journal/today
    contacts.py        # GET /api/contacts, /contacts/stale
    transport.py       # GET /api/transport/search, /transport/route
    weather.py         # GET /api/weather, /weather/forecast
  db/
    models.py          # SQLAlchemy-Modelle (7 Tabellen)
    database.py        # Engine + SessionLocal + init_db()
frontend/src/routes/
  +page.svelte         # Dashboard (Termine, Erinnerungen, Quick-Chat)
  chat/                # Streaming KI-Chat
  messages/            # Unified Inbox + Draft-UI
  notes/               # Obsidian-Vault-Suche via RAG
  calendar/            # Kalenderansicht
  transport/           # ÖBB-Verbindungssuche
  journal/             # Tages-Journal (abends 21:00 Banner)
  contacts/            # Kontakt-Gedächtnis
  weekly/              # Weekly Review (manuell + Sonntag automatisch)
```

## Automatische Jobs (APScheduler)

| Zeit | Job |
|------|-----|
| alle 5 min | Telegram Long-Polling, E-Mail IMAP, Signal |
| alle 15 min | Apple Calendar (CalDAV), Reminders (CalDAV) |
| stündlich | Obsidian-Vault in ChromaDB indexieren |
| täglich 07:00 | Morning Briefing → Obsidian `Daily/YYYY-MM-DD.md` |
| täglich 21:00 | Journal-Banner im Frontend |
| Sonntag 18:00 | Weekly Review → Obsidian `Weekly Reviews/KW-XX-YYYY.md` |

## Feature-Flags

Alle Integrationen in `.env` einzeln ein/ausschalten:
```
ENABLE_OBSIDIAN=true
ENABLE_APPLE_CALENDAR=true
ENABLE_APPLE_REMINDERS=true
ENABLE_APPLE_NOTES=false      # Kein Windows-Support (Apple Notes hat keine offizielle API)
ENABLE_EMAIL=false         # App-Passwort nötig
ENABLE_TELEGRAM=false      # Bot-Token nötig
ENABLE_SIGNAL=false        # signal-cli + Verlinkung nötig
ENABLE_WHATSAPP=false      # whatsapp-web.py (Risiko: ToS)
ENABLE_WEATHER=false       # OpenWeatherMap-Key nötig
```

## Wichtige Design-Entscheide

- **Draft-first**: KI sendet NIEMALS automatisch. `POST /api/drafts/{id}/send` erfordert explizite Bestätigung.
- **ChromaDB embedded**: Läuft im FastAPI-Prozess, kein separater Server.
- **SQLite**: Single-user, backup-kompatibel.
- **8 GB RAM**: `mistral:7b` und `nomic-embed-text` nicht gleichzeitig — Scheduler indexiert wenn kein Chat aktiv.

## Neue Integration hinzufügen

1. `backend/connectors/meine_integration.py` erstellen (erbt `Connector`)
2. Feature-Flag in `config.py` + `.env.example` eintragen
3. In `backend/scheduler.py` zum passenden Sync-Job hinzufügen
4. Optional: API-Route in `backend/api/` + Frontend-Seite
