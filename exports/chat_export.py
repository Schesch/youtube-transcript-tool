"""
Chat-Export: Textuelle Antworten als .txt, tabellarische als .xlsx.
"""

import io
import logging
from pathlib import Path
from typing import List

import pandas as pd

logger = logging.getLogger(__name__)


def export_chat_txt(
    question: str,
    answer: str,
    run_dir: str,
    index: int,
) -> Path:
    """
    Exportiert eine Chat-Antwort als .txt-Datei.
    Gibt den Dateipfad zurück.
    """
    filename = f"yt_chat_summary_{index:03d}.txt"
    path = Path(run_dir) / filename

    content = f"Frage: {question}\n\n{'='*60}\n\nAntwort:\n\n{answer}\n"
    path.write_text(content, encoding="utf-8")

    logger.info("Chat-TXT exportiert: %s", filename)
    return path


def export_chat_excel(
    table_rows: List[List[str]],
    run_dir: str,
    index: int,
) -> "tuple[Path, bytes]":
    """
    Exportiert Tabellendaten als .xlsx-Datei mit genau einem Sheet.
    Gibt (Dateipfad, Bytes) zurück.
    """
    if not table_rows or len(table_rows) < 2:
        raise ValueError("Zu wenige Daten für eine Tabelle")

    header = table_rows[0]
    data = table_rows[1:]

    df = pd.DataFrame(data, columns=header)

    filename = f"yt_chat_table_{index:03d}.xlsx"
    path = Path(run_dir) / filename

    df.to_excel(str(path), index=False, sheet_name="Ergebnis")

    buf = io.BytesIO()
    df.to_excel(buf, index=False, sheet_name="Ergebnis")
    buf.seek(0)
    excel_bytes = buf.getvalue()

    logger.info("Chat-Excel exportiert: %s (%d Zeilen)", filename, len(data))
    return path, excel_bytes
