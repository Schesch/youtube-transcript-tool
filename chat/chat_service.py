"""
Chat-Service: Anthropic Sonnet API-Aufruf und Antwortverarbeitung.
"""

import logging
import re
from typing import List, Dict
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class ChatResponse:
    """Antwort des Chat-Service."""
    text: str                    # Vollständige Antwort
    has_table: bool              # Enthält Markdown-Tabelle
    table_rows: List[List[str]]  # Geparste Tabellenzeilen (inkl. Header)
    error: str                   # Fehlermeldung (leer bei Erfolg)


def _parse_markdown_table(text: str) -> List[List[str]]:
    """
    Extrahiert eine Markdown-Tabelle aus dem Antworttext.
    Gibt Liste von Zeilen zurück, erste Zeile = Header.
    """
    lines = text.strip().split("\n")
    table_lines = []
    in_table = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            # Separator-Zeile überspringen (|---|---|)
            if re.match(r"^\|[\s\-:|]+\|$", stripped):
                in_table = True
                continue
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if cells:
                table_lines.append(cells)
                in_table = True
        elif in_table:
            # Tabelle endet
            break

    return table_lines


def send_message(
    system_prompt: str,
    messages: List[Dict[str, str]],
    api_key: str,
) -> ChatResponse:
    """
    Sendet eine Nachricht an Anthropic Sonnet und gibt die Antwort zurück.

    Args:
        system_prompt: System-Prompt mit Kontext
        messages: Chat-Verlauf [{"role": "user"/"assistant", "content": "..."}]
        api_key: Anthropic API Key

    Returns:
        ChatResponse mit Antworttext und ggf. Tabellendaten
    """
    logger.info("Chat-Anfrage gestartet (%d Nachrichten im Verlauf)", len(messages))

    try:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)

        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=4096,
            system=system_prompt,
            messages=messages,
        )

        answer_text = ""
        for block in response.content:
            if hasattr(block, "text"):
                answer_text += block.text

        if not answer_text:
            return ChatResponse(
                text="Keine Antwort vom Modell erhalten.",
                has_table=False, table_rows=[], error="Leere Antwort",
            )

        # Tabelle parsen, falls vorhanden
        table_rows = _parse_markdown_table(answer_text)
        has_table = len(table_rows) >= 2  # Mindestens Header + 1 Datenzeile

        logger.info(
            "Chat-Antwort erhalten: %d Zeichen, Tabelle: %s",
            len(answer_text), has_table,
        )

        return ChatResponse(
            text=answer_text,
            has_table=has_table,
            table_rows=table_rows,
            error="",
        )

    except Exception as e:
        error_msg = str(e)
        logger.error("Chat-Fehler: %s", error_msg)

        # Benutzerfreundliche Fehlermeldungen
        if "authentication" in error_msg.lower() or "api key" in error_msg.lower():
            friendly = "Der API Key ist ungültig. Bitte prüfen Sie Ihre .env-Datei."
        elif "rate" in error_msg.lower():
            friendly = "Zu viele Anfragen. Bitte warten Sie einen Moment."
        elif "timeout" in error_msg.lower():
            friendly = "Die Anfrage hat zu lange gedauert. Bitte versuchen Sie es erneut."
        else:
            friendly = f"Fehler bei der Chat-Anfrage: {error_msg}"

        return ChatResponse(
            text="", has_table=False, table_rows=[], error=friendly,
        )
