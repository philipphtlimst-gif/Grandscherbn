#!/usr/bin/env bash
# Funktioniert auf Linux/macOS und Windows (Git Bash / WSL)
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
echo "  1. .env anpassen:"
echo "     - OBSIDIAN_VAULT_PATH=C:/Users/Philipp/Documents/Obsidian/MeinVault"
echo "     - ICLOUD_USERNAME=deine@icloud.com"
echo "     - ICLOUD_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx  (App-Passwort von appleid.apple.com)"
echo "  2. Ollama installieren: https://ollama.com"
echo "  3. Modelle laden: ollama pull mistral:7b && ollama pull nomic-embed-text"
echo "  4. Backend starten: uv run uvicorn backend.main:app --reload"
echo "  5. Frontend starten: cd frontend && pnpm dev"
echo ""
echo "  → Dashboard: http://localhost:5173"
