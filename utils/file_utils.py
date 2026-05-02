"""
Hilfsfunktionen für Dateibenennung, Run-Verzeichnisse und Slug-Erzeugung.
"""

import re
import uuid
from pathlib import Path
from datetime import datetime

from utils.config import TMP_DIR


def create_run_dir() -> Path:
    """
    Erzeugt ein eindeutiges Run-Verzeichnis unter tmp/yt/<timestamp>_<id>/.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    short_id = uuid.uuid4().hex[:6]
    run_dir = TMP_DIR / "yt" / f"{timestamp}_{short_id}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def slugify(text: str, max_length: int = 60) -> str:
    """
    Erzeugt einen dateinamenfreundlichen Slug aus einem beliebigen Text.
    """
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "_", text)
    text = re.sub(r"-+", "-", text)
    text = text.strip("_-")
    return text[:max_length] if text else "unnamed"


def make_filename(index: int, slug: str) -> str:
    """
    Erzeugt einen Dateinamen nach Konvention: yt_001_slug.txt
    """
    return f"yt_{index:03d}_{slugify(slug)}.txt"
