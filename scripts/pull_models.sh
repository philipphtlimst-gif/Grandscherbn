#!/usr/bin/env bash
set -e
echo "→ Lade mistral:7b (~4.1 GB)..."
ollama pull mistral:7b
echo "→ Lade nomic-embed-text (~274 MB)..."
ollama pull nomic-embed-text
echo "✓ Alle Modelle bereit!"
