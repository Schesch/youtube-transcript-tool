"""
YouTube Transcript Service: Video-IDs validieren, Titel ermitteln, Transkripte laden.
"""

import re
import logging
from dataclasses import dataclass

from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
    VideoUnplayable,
    InvalidVideoId,
    RequestBlocked,
    IpBlocked,
)

logger = logging.getLogger(__name__)


@dataclass
class TranscriptResult:
    """Ergebnis eines Transcript-Abrufs für ein einzelnes Video."""
    video_id: str
    url: str
    title: str
    status: str          # Erfolgreich | Nicht verfügbar | Fehlgeschlagen
    text: str            # Transkripttext (leer bei Fehler)
    error_message: str   # Fehlermeldung (leer bei Erfolg)


def _fetch_title_from_id(video_id: str) -> str:
    """
    Versucht den Videotitel über eine einfache HTTP-Anfrage zu ermitteln.
    Fällt auf die Video-ID zurück, wenn kein Titel ermittelbar ist.
    """
    import urllib.request
    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            html = resp.read().decode("utf-8", errors="replace")
        m = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
        if m:
            title = m.group(1).replace(" - YouTube", "").strip()
            if title:
                return title
    except Exception as e:
        logger.debug("Titel nicht ermittelbar für %s: %s", video_id, e)
    return video_id


def fetch_transcript(video_id: str) -> TranscriptResult:
    """
    Lädt das Transkript eines einzelnen Videos.
    Nur Originalsprache, kein Fallback auf andere Sprachen.
    """
    url = f"https://www.youtube.com/watch?v={video_id}"
    title = _fetch_title_from_id(video_id)

    try:
        ytt = YouTubeTranscriptApi()
        transcript_list = ytt.list(video_id)

        # Erstes verfügbares Transkript nehmen (Originalsprache)
        transcript = None
        for t in transcript_list:
            transcript = t
            break

        if transcript is None:
            return TranscriptResult(
                video_id=video_id, url=url, title=title,
                status="Nicht verfügbar", text="",
                error_message="Kein Transkript vorhanden",
            )

        fetched = transcript.fetch()
        lines = [snippet.text for snippet in fetched]
        full_text = "\n".join(lines)

        logger.info(
            "Transkript geladen: %s (%s, %d Zeilen)",
            video_id, transcript.language, len(lines),
        )

        return TranscriptResult(
            video_id=video_id, url=url, title=title,
            status="Erfolgreich", text=full_text,
            error_message="",
        )

    except (TranscriptsDisabled, NoTranscriptFound):
        logger.warning("Transkript nicht verfügbar: %s", video_id)
        return TranscriptResult(
            video_id=video_id, url=url, title=title,
            status="Nicht verfügbar", text="",
            error_message="Transkript deaktiviert oder nicht vorhanden",
        )

    except (VideoUnavailable, VideoUnplayable, InvalidVideoId) as e:
        logger.warning("Video nicht verfügbar: %s — %s", video_id, e)
        return TranscriptResult(
            video_id=video_id, url=url, title=title,
            status="Fehlgeschlagen", text="",
            error_message=str(e),
        )

    except (RequestBlocked, IpBlocked) as e:
        logger.error("YouTube blockiert Anfrage: %s — %s", video_id, e)
        return TranscriptResult(
            video_id=video_id, url=url, title=title,
            status="Fehlgeschlagen", text="",
            error_message="Anfrage von YouTube blockiert",
        )

    except Exception as e:
        logger.error("Unerwarteter Fehler bei %s: %s", video_id, e)
        return TranscriptResult(
            video_id=video_id, url=url, title=title,
            status="Fehlgeschlagen", text="",
            error_message=str(e),
        )
