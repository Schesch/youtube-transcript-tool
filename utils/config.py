"""
Konfigurationshelfer: lädt .env und stellt App-Einstellungen bereit.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).parent.parent
TMP_DIR = ROOT_DIR / "tmp"


def load_env() -> dict:
    """
    Lädt .env und gibt einen Status-Dict zurück.
    Gibt niemals den API Key selbst zurück.
    """
    env_path = ROOT_DIR / ".env"
    found = load_dotenv(dotenv_path=env_path, override=True)

    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    key_ok = bool(api_key and api_key.strip())

    return {
        "env_file_found": found,
        "api_key_configured": key_ok,
    }


def get_api_key() -> "str | None":
    """
    Gibt den Anthropic API Key zurück, oder None wenn nicht gesetzt.
    Nur intern verwenden – niemals im UI anzeigen.
    """
    return os.getenv("ANTHROPIC_API_KEY") or None
