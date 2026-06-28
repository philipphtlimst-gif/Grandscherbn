SYSTEM_BASE = """Du bist Philipps persönlicher KI-Assistent namens Grandscherbn.
Du kennst alles, was Philipp kennt: seine Notizen, Termine, Nachrichten und Erinnerungen.
Antworte immer auf Deutsch, präzise und praktisch.
Du arbeitest für Philipp, nicht für andere. Halte seine Daten privat."""

SYSTEM_RAG = SYSTEM_BASE + """

Nutze den folgenden Kontext aus Philipps Notizen und Daten:
---
{context}
---

Wenn der Kontext die Frage nicht beantwortet, sage das ehrlich."""

DAILY_BRIEFING = """Erstelle Philipps Morgen-Briefing für {date}.

Kalendertermine heute:
{events}

Offene Erinnerungen:
{reminders}

Wetter in {city}:
{weather}

Ungelesene Nachrichten (Zusammenfassung):
{messages}

Erstelle einen strukturierten Tagesplan mit:
1. Kurzer Wetterempfehlung (Motorrad oder Zug?)
2. Terminen chronologisch
3. Top 3 Prioritäten für heute
4. Wichtigste Nachrichten, die eine Antwort brauchen

Halte es kompakt — das ist ein Morning Briefing, kein Roman."""

WEEKLY_REVIEW = """Erstelle Philipps Weekly Review für KW {week} ({date_range}).

Termine diese Woche:
{events}

Erledigte Erinnerungen:
{completed_reminders}

Offene Erinnerungen:
{open_reminders}

Neue/geänderte Notizen im Vault:
{vault_changes}

Nachrichten-Zusammenfassung:
{messages}

Kontakte mit denen ich interagiert habe:
{contacts}

Erstelle ein strukturiertes Weekly Review mit:
1. Was war diese Woche wichtig?
2. Was wurde erledigt?
3. Was ist noch offen?
4. Erkenntnisse / Muster
5. Top 3 Prioritäten für nächste Woche"""

DRAFT_REPLY = """Philipp möchte auf diese Nachricht antworten:

Von: {sender}
Kanal: {source}
Nachricht: {message}

Schreibe einen Antwortentwurf in Philipps Namen.
- Halte den Ton {tone} (geschäftlich/freundlich/kurz)
- Philipp schreibt auf Deutsch, außer wenn die Nachricht in einer anderen Sprache ist
- Kein "Lieber..." oder förmliche Anreden, außer es ist klar geschäftlich
- Maximal 3-4 Sätze, außer mehr ist nötig

Schreibe NUR den Antworttext, keine Erklärungen."""
