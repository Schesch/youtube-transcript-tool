"""
Export-Hilfen: TXT-Dateien schreiben und ZIP-Archive erzeugen.
"""

import io
import zipfile
import logging
from pathlib import Path
from typing import List

logger = logging.getLogger(__name__)


def write_txt(path: Path, content: str) -> None:
    """Schreibt Inhalt als UTF-8-Textdatei."""
    path.write_text(content, encoding="utf-8")
    logger.info("TXT geschrieben: %s", path.name)


def create_zip(txt_paths: List[Path]) -> bytes:
    """
    Erzeugt ein ZIP-Archiv aus einer Liste von TXT-Dateipfaden.
    Gibt die ZIP-Bytes zurück (für st.download_button).
    """
    buf = io.BytesIO()
    files_added = 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in txt_paths:
            try:
                if p.exists():
                    zf.write(p, arcname=p.name)
                    files_added += 1
            except Exception as e:
                logger.warning("Konnte Datei nicht zum ZIP hinzufügen: %s — %s", p.name, e)
    buf.seek(0)
    logger.info("ZIP erzeugt mit %d/%d Dateien", files_added, len(txt_paths))
    return buf.getvalue()
