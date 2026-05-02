"""
URL-Validierung und YouTube-Hilfen.
"""

import re


def extract_video_id(url: str) -> "str | None":
    """
    Extrahiert die YouTube-Video-ID aus verschiedenen URL-Formaten
    (watch?v=, youtu.be/, embed/, shorts/).
    Gibt None zurück, wenn keine ID erkannt wird.
    """
    patterns = [
        r"(?:v=|/v/)([a-zA-Z0-9_-]{11})",
        r"youtu\.be/([a-zA-Z0-9_-]{11})",
        r"embed/([a-zA-Z0-9_-]{11})",
        r"shorts/([a-zA-Z0-9_-]{11})",
    ]
    for pat in patterns:
        m = re.search(pat, url)
        if m:
            return m.group(1)
    return None
