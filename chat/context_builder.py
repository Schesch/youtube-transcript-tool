"""
Kontextaufbereitung: Liest die .txt-Dateien eines Runs und bereitet
den Kontext für den LLM-Aufruf auf.
"""

import logging
from pathlib import Path
from typing import List, Tuple

logger = logging.getLogger(__name__)

# Maximale Gesamtlänge des Kontexts in Zeichen (ca. 150k Zeichen ≈ ~40k Tokens)
MAX_CONTEXT_CHARS = 150_000


def load_run_files(run_dir: str) -> List[Tuple[str, str]]:
    """
    Liest alle .txt-Dateien aus dem Run-Verzeichnis.
    Gibt eine Liste von (Dateiname, Inhalt) zurück.
    """
    path = Path(run_dir)
    if not path.exists():
        logger.warning("Run-Verzeichnis nicht gefunden: %s", run_dir)
        return []

    files = sorted(path.glob("*.txt"))
    results = []
    for f in files:
        # Chat-Export-Dateien nicht als Kontext laden
        if "_chat_summary_" in f.name or "_chat_table_" in f.name:
            continue
        try:
            content = f.read_text(encoding="utf-8")
            if content.strip():
                results.append((f.name, content))
        except Exception as e:
            logger.warning("Konnte Datei nicht lesen: %s — %s", f.name, e)

    logger.info("Kontext geladen: %d Dateien aus %s", len(results), run_dir)
    return results


def build_context_prompt(files: List[Tuple[str, str]]) -> str:
    """
    Baut den Kontextblock für den System-Prompt aus den Run-Dateien.
    Kürzt bei Bedarf die Inhalte, um innerhalb des Kontextlimits zu bleiben.
    """
    if not files:
        return ""

    parts = []
    total_len = 0

    for filename, content in files:
        header = f"\n--- Datei: {filename} ---\n"
        available = MAX_CONTEXT_CHARS - total_len - len(header) - 100
        if available <= 0:
            logger.warning("Kontextlimit erreicht, überspringe: %s", filename)
            break

        if len(content) > available:
            content = content[:available] + "\n[... Inhalt gekürzt ...]"

        parts.append(header + content)
        total_len += len(header) + len(content)

    return "\n".join(parts)


def build_system_prompt(files: List[Tuple[str, str]]) -> str:
    """
    Erstellt den vollständigen System-Prompt für den Chat (YouTube-Transkripte).
    """
    context = build_context_prompt(files)

    return f"""Du bist ein hilfreicher Assistent für die Analyse von YouTube-Transkripten.

## Deine Aufgabe
Du beantwortest Fragen zu den folgenden extrahierten YouTube-Transkripten.

## Regeln
- Antworte immer auf Deutsch.
- Basiere deine Antworten ausschließlich auf den bereitgestellten Inhalten.
- Wenn eine Information nicht in den Inhalten enthalten ist, sage das klar.
- Halte deine Antworten präzise und gut strukturiert.
- Wenn der User eine Tabelle, tabellarische Übersicht, Excel oder strukturierte Daten verlangt,
  antworte mit einer Markdown-Tabelle. Beginne die Tabelle direkt mit der Kopfzeile (| Spalte1 | Spalte2 |).
- Wenn der User eine Zusammenfassung verlangt, fasse die Kernaussagen zusammen.

## Extrahierte Transkripte
{context}
"""
