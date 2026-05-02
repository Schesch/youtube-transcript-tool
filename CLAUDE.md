# CLAUDE.md – Grundlegende Beschreibung des Projektes

## Projektziel
- Lokaler MVP eines YouTube-Transkript-Tools für Demo- und Präsentationszwecke.
- Die Anwendung läuft nur auf Localhost.
- Das UI ist auf Deutsch.
- Schlichtes, professionelles SBS-Branding (Farben, Jost-Font, kein Logo, kein Footer).
- Genau ein Use Case: Extraktion von YouTube-Transkripten aus mehreren Links.
- Ergebnisse werden als TXT-Dateien und ZIP zum Download bereitgestellt.
- Nach erfolgreicher Extraktion kann der User mit den Transkripten über ein Chatfenster interagieren.
- Im Chat stehen zwei Vorlagen-Buttons zur Verfügung:
  - **Zusammenfassung** (Gesamtüberblick + Bullet-Points pro Video)
  - **Strukturierte Übersicht** (Markdown-Tabelle + Detailblöcke pro Video → Excel-Download)

---

## Projektkontext
- MVP zum Vorzeigen, kein produktionsreifes System.
- Fokus: stabile Demo, saubere UX, schnelle Verarbeitung, modularer Code.
- Keine unnötige Enterprise-Architektur, aber sauber genug, um erweiterbar zu bleiben.

---

## Tech Stack
- Sprache: Python
- Frontend: Streamlit
- YouTube Transcript Extraction: `youtube-transcript-api`
- LLM für Chat und Nachverarbeitung: Anthropic Sonnet via API Key aus `.env`
- Datenverarbeitung: `pandas`, `openpyxl`
- Download / Archivierung: `.txt` pro Video, `.zip` für Sammeldownload, `.xlsx` für Tabellen aus dem Chat
- Konfiguration: `.env` für Secrets, keine harten API Keys im Code

---

## Ordnerstruktur
- `app.py` — Streamlit-Einstiegspunkt
- `ui/`
  - `youtube_view.py` — Eingabe, Verarbeitung, Ergebnisliste, Downloads
  - `chat_component.py` — Chatfenster mit Vorlagen-Buttons
- `youtube/`
  - `transcript_service.py` — Video-IDs validieren, Titel ermitteln, Transkripte laden
- `chat/`
  - `chat_service.py` — Anthropic-Aufruf, Tabellen-Parser
  - `context_builder.py` — Kontextaufbereitung, System-Prompt
- `exports/`
  - `export_utils.py` — TXT, ZIP
  - `chat_export.py` — TXT- und Excel-Export aus Chat-Antworten
- `utils/`
  - `config.py` — `.env` laden, API-Key holen
  - `file_utils.py` — Run-Verzeichnisse, Dateinamen, Slugify
  - `url_utils.py` — `extract_video_id`
- `tmp/yt/<timestamp>_<id>/` — temporäre Run-Daten

---

## Coding Guidelines
- Saubere, kleine, klar benannte Funktionen.
- Einfache, robuste Lösungen vor Klassenhierarchien.
- Hilfreiches Logging für: Run-Start, geladene Videos, Fehler, Exports, Chat.
- Erwartbare Fehler sauber abfangen, App soll nicht hart abbrechen.
- Streamlit Session State gezielt und sparsam nutzen.
- Keine sensiblen Daten loggen, API Keys nie hardcoden.

---

## Performance-Regeln
- Doppelte Video-IDs in der Eingabe deduplizieren.
- LLM-Aufrufe nur, wenn der User sie auslöst.
- Chat arbeitet immer nur auf den Daten des aktuellen Runs.

---

## Grundlogik des Systems
1. User fügt mehrere YouTube-Links ein (eine URL pro Zeile).
2. Tool validiert IDs und dedupliziert.
3. Pro Video wird das Transkript in der Originalsprache geladen.
4. Erfolgreiche Transkripte werden als `.txt` gespeichert (Header mit Titel + URL).
5. Ergebnisliste mit Status pro Video, einzelne TXT-Downloads und ZIP-Sammeldownload.
6. Chat wird sichtbar, sobald mindestens ein Transkript vorhanden ist.
7. Chat erlaubt freie Fragen sowie zwei Vorlagen-Buttons.

---

## LLM-Nutzung
- Anthropic Sonnet (`claude-sonnet-4-20250514`) via API-Key aus `.env`.
- Nur für Chat / Nachverarbeitung (Zusammenfassung, Strukturierung, freie Fragen).
- Antworten basieren ausschließlich auf den extrahierten Transkripten des aktuellen Runs.

---

## Abgrenzung
- Kein Crawl4AI, keine Webseiten-Extraktion mehr.
- Keine Produktions-Deployment-Logik, keine Nutzerverwaltung, keine Datenbank.
- Kein Multi-Tab-UI mehr.
