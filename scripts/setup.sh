#!/usr/bin/env bash
set -e

echo "=== Grandscherbn Setup ==="

# Python-Abhängigkeiten
echo "→ Python-Abhängigkeiten installieren..."
uv sync

# .env erstellen falls nicht vorhanden
if [ ! -f .env ]; then
  cp .env.example .env
  echo "→ .env aus .env.example erstellt — bitte anpassen!"
fi

# Frontend-Abhängigkeiten
echo "→ Frontend-Abhängigkeiten installieren..."
cd frontend && pnpm install && cd ..

echo ""
echo "✓ Setup abgeschlossen!"
echo ""
echo "Nächste Schritte:"
echo "  1. .env anpassen (OBSIDIAN_VAULT_PATH etc.)"
echo "  2. Ollama installieren: https://ollama.com"
echo "  3. Modell laden: ollama pull mistral:7b && ollama pull nomic-embed-text"
echo "  4. Backend starten: uv run uvicorn backend.main:app --reload"
echo "  5. Frontend starten: cd frontend && pnpm dev"
echo ""
echo "  → Dashboard: http://localhost:5173"
