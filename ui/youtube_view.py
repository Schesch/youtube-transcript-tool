"""
YouTube Transkripte – Eingabe, Verarbeitung, Ergebnisliste und Download.
"""

import logging
import streamlit as st

from utils.url_utils import extract_video_id
from utils.file_utils import create_run_dir, make_filename
from exports.export_utils import write_txt, create_zip
from youtube.transcript_service import fetch_transcript
from ui.chat_component import render_chat

logger = logging.getLogger(__name__)


def _parse_input(raw: str):
    """
    Parst die Eingabe: URLs zeilenweise, bereinigt, validiert, dedupliziert.
    Gibt (valid_ids, invalid_lines) zurück.
    """
    seen_ids = set()
    valid_ids = []
    invalid_lines = []

    for line in raw.strip().splitlines():
        line = line.strip()
        if not line:
            continue

        vid = extract_video_id(line)
        if vid and vid not in seen_ids:
            seen_ids.add(vid)
            valid_ids.append(vid)
        elif vid and vid in seen_ids:
            pass  # Duplikat, leise ignorieren
        else:
            invalid_lines.append(line)

    return valid_ids, invalid_lines


def render() -> None:
    st.write(
        "Geben Sie mehrere YouTube-Links ein (eine URL pro Zeile). "
        "Das Tool extrahiert das Transkript jedes Videos in der Originalsprache."
    )

    # ── Eingabebereich ─────────────────────────────────────────────────────
    raw_input = st.text_area(
        "YouTube-Links",
        height=150,
        placeholder="https://www.youtube.com/watch?v=...\nhttps://youtu.be/...",
        key="yt_input",
    )

    start_clicked = st.button("▶ Transkripte extrahieren", key="yt_start")

    # ── Verarbeitung ───────────────────────────────────────────────────────
    if start_clicked:
        if not raw_input or not raw_input.strip():
            st.warning("Bitte geben Sie mindestens einen YouTube-Link ein.")
            return

        video_ids, invalid = _parse_input(raw_input)

        if invalid:
            st.warning(
                f"{len(invalid)} ungültige Zeile(n) übersprungen: "
                + ", ".join(invalid[:5])
                + ("…" if len(invalid) > 5 else "")
            )

        if not video_ids:
            st.error("Keine gültigen YouTube-Links erkannt.")
            return

        # Chat-State zurücksetzen bei neuem Run
        for k in (
            "yt_chat_messages",
            "yt_chat_export_count",
            "yt_pending_prompt",
            "yt_chat_delete",
        ):
            if k in st.session_state:
                del st.session_state[k]

        # Run-Verzeichnis erstellen
        run_dir = create_run_dir()
        logger.info("YT Run gestartet: %s (%d Videos)", run_dir, len(video_ids))

        results = []
        txt_paths = []

        progress = st.progress(0, text="Transkripte werden geladen…")

        for i, vid in enumerate(video_ids):
            progress.progress(
                (i) / len(video_ids),
                text=f"Verarbeite Video {i + 1} von {len(video_ids)}…",
            )
            result = fetch_transcript(vid)
            results.append(result)

            # TXT schreiben, wenn erfolgreich
            if result.status == "Erfolgreich" and result.text:
                fname = make_filename(i + 1, result.title)
                fpath = run_dir / fname
                header = f"Titel: {result.title}\nURL: {result.url}\n\n"
                write_txt(fpath, header + result.text)
                txt_paths.append(fpath)

        progress.progress(1.0, text="Fertig!")

        # Ergebnisse in Session State speichern
        st.session_state["yt_results"] = results
        st.session_state["yt_txt_paths"] = txt_paths
        st.session_state["yt_run_dir"] = str(run_dir)

        logger.info(
            "YT Run abgeschlossen: %d erfolgreich, %d nicht verfügbar/fehlgeschlagen",
            sum(1 for r in results if r.status == "Erfolgreich"),
            sum(1 for r in results if r.status != "Erfolgreich"),
        )

    # ── Ergebnisanzeige ───────────────────────────────────────────────────
    if "yt_results" in st.session_state:
        results = st.session_state["yt_results"]
        txt_paths = st.session_state.get("yt_txt_paths", [])

        st.divider()
        st.markdown("### Ergebnisse")

        # Zusammenfassung
        n_ok = sum(1 for r in results if r.status == "Erfolgreich")
        n_na = sum(1 for r in results if r.status == "Nicht verfügbar")
        n_err = sum(1 for r in results if r.status == "Fehlgeschlagen")
        st.write(
            f"**{n_ok}** erfolgreich · **{n_na}** nicht verfügbar · **{n_err}** fehlgeschlagen"
        )

        # ZIP-Download
        if txt_paths:
            try:
                zip_bytes = create_zip(txt_paths)
                st.download_button(
                    label="📦 Alle Transkripte als ZIP herunterladen",
                    data=zip_bytes,
                    file_name="youtube_transkripte.zip",
                    mime="application/zip",
                    key="yt_zip_download",
                )
            except Exception as e:
                logger.error("ZIP-Erstellung fehlgeschlagen: %s", e)

        # Ergebnistabelle
        for i, result in enumerate(results):
            col_title, col_status, col_dl = st.columns([4, 2, 2])

            with col_title:
                st.write(f"**{result.title}**")
                st.caption(result.url)

            with col_status:
                if result.status == "Erfolgreich":
                    st.success(result.status)
                elif result.status == "Nicht verfügbar":
                    st.warning(result.status)
                else:
                    st.error(result.status)
                    if result.error_message:
                        st.caption(result.error_message)

            with col_dl:
                if result.status == "Erfolgreich" and i < len(txt_paths):
                    matching = [
                        p for p in txt_paths
                        if p.name.startswith(f"yt_{i + 1:03d}_")
                    ]
                    if matching:
                        fpath = matching[0]
                        st.download_button(
                            label="📄 TXT",
                            data=fpath.read_bytes(),
                            file_name=fpath.name,
                            mime="text/plain",
                            key=f"yt_dl_{i}",
                        )

        # ── Chat ─────────────────────────────────────────────────────────────
        if txt_paths:
            st.divider()
            render_chat(st.session_state["yt_run_dir"])
