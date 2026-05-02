"""
Chat-Komponente für die YouTube-Transkript-App.
Zeigt Chatfenster, verwaltet Verlauf, Vorlagen-Buttons und Downloads.
"""

import logging
import streamlit as st
import pandas as pd

from utils.config import get_api_key
from chat.context_builder import load_run_files, build_system_prompt
from chat.chat_service import send_message
from exports.chat_export import export_chat_txt, export_chat_excel

logger = logging.getLogger(__name__)


TEMPLATE_SUMMARY = (
    "Erstelle eine prägnante Zusammenfassung der vorliegenden YouTube-Transkripte. "
    "Beginne mit einer Gesamtübersicht (3–5 Sätze), gefolgt von den Kernaussagen "
    "pro Video als Bulletpoints unter dem jeweiligen Videotitel."
)

TEMPLATE_STRUCTURED = (
    "Erstelle EINE einzige Markdown-Tabelle, die alle vorliegenden YouTube-Videos "
    "vergleichend gegenüberstellt. Verwende genau diese Spalten:\n\n"
    "`Titel | Hauptthema | Kernaussagen | Schlüsselbegriffe | Zielgruppe`\n\n"
    "Regeln:\n"
    "- Genau eine Zeile pro Video.\n"
    "- Zellen kompakt halten: Stichworte oder kurze Phrasen, keine ganzen Sätze.\n"
    "- Mehrere Punkte innerhalb einer Zelle mit ` · ` trennen.\n"
    "- Keine weiteren Tabellen, keine Detailabschnitte pro Video.\n\n"
    "Schreibe direkt unter die Tabelle einen kurzen erläuternden Absatz "
    "(2–4 Sätze), der die wichtigsten Gemeinsamkeiten oder Unterschiede "
    "zwischen den Videos zusammenfasst."
)

# Session-State-Keys (alle mit yt_-Prefix für Konsistenz mit den Run-Dirs)
STATE_MESSAGES = "yt_chat_messages"
STATE_EXPORT_COUNT = "yt_chat_export_count"
STATE_DELETE = "yt_chat_delete"
STATE_PENDING = "yt_pending_prompt"


def render_chat(run_dir: str) -> None:
    """
    Rendert die Chat-Komponente. Setzt voraus, dass mindestens ein Transkript
    im Run-Verzeichnis liegt.
    """
    api_key = get_api_key()
    if not api_key:
        st.info(
            "💬 Der Chat steht zur Verfügung, sobald ein gültiger "
            "Anthropic API Key in der `.env`-Datei konfiguriert ist."
        )
        return

    if STATE_MESSAGES not in st.session_state:
        st.session_state[STATE_MESSAGES] = []
    if STATE_EXPORT_COUNT not in st.session_state:
        st.session_state[STATE_EXPORT_COUNT] = 0

    files = load_run_files(run_dir)
    if not files:
        st.warning("Keine Dateien im aktuellen Run gefunden. Chat nicht verfügbar.")
        return

    system_prompt = build_system_prompt(files)

    # ── Löschung verarbeiten (falls angefordert) ─────────────────────────
    if STATE_DELETE in st.session_state:
        idx_to_delete = st.session_state[STATE_DELETE]
        messages = st.session_state[STATE_MESSAGES]
        if 0 <= idx_to_delete < len(messages):
            msg = messages[idx_to_delete]
            if msg["role"] == "user" and idx_to_delete + 1 < len(messages):
                del messages[idx_to_delete:idx_to_delete + 2]
            elif msg["role"] == "assistant" and idx_to_delete - 1 >= 0:
                del messages[idx_to_delete - 1:idx_to_delete + 1]
            else:
                del messages[idx_to_delete]
        del st.session_state[STATE_DELETE]

    # ── Chat-Header ───────────────────────────────────────────────────────
    st.markdown("### 💬 Chat")
    st.caption(
        f"Stellen Sie Fragen zu den extrahierten Transkripten ({len(files)} Dateien). "
        "Sie können auch Zusammenfassungen oder Tabellen anfordern."
    )

    # ── Vorlagen-Buttons über dem Chat-Input ──────────────────────────────
    st.caption("Vorlagen — direkt absenden:")
    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        if st.button(
            "📝  Zusammenfassung\nGesamtüberblick + Kernaussagen pro Video",
            key="yt_tpl_summary",
            use_container_width=True,
            help="Erstellt eine prägnante Zusammenfassung aller Transkripte mit Bullet-Points pro Video.",
        ):
            st.session_state[STATE_PENDING] = TEMPLATE_SUMMARY
            st.rerun()
    with btn_col2:
        if st.button(
            "🗂  Vergleichstabelle\nEine Tabelle mit allen Videos im Überblick",
            key="yt_tpl_structured",
            use_container_width=True,
            help="Erzeugt eine Markdown-Tabelle (eine Zeile pro Video) mit Excel-Download und einem kurzen Vergleichstext darunter.",
        ):
            st.session_state[STATE_PENDING] = TEMPLATE_STRUCTURED
            st.rerun()

    # ── Eingabefeld ──────────────────────────────────────────────────────
    user_input = st.chat_input(
        "Stellen Sie eine Frage zu den Inhalten…",
        key="yt_chat_input",
    )

    # Vorlagen-Klick wird wie eine User-Eingabe behandelt
    if not user_input and STATE_PENDING in st.session_state:
        user_input = st.session_state.pop(STATE_PENDING)

    # ── Bisherigen Verlauf anzeigen ───────────────────────────────────────
    messages = st.session_state[STATE_MESSAGES]
    pair_index = 0
    for i, msg in enumerate(messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

            if msg["role"] == "assistant":
                for dl in msg.get("downloads", []):
                    if dl["type"] == "txt":
                        st.download_button(
                            label="📄 Antwort als TXT",
                            data=dl["data"],
                            file_name=dl["filename"],
                            mime="text/plain",
                            key=dl["key"],
                        )
                    elif dl["type"] == "xlsx":
                        st.download_button(
                            label="📊 Tabelle als Excel",
                            data=dl["data"],
                            file_name=dl["filename"],
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            key=dl["key"],
                        )

                if "table_df" in msg:
                    st.dataframe(msg["table_df"], use_container_width=True)

        if msg["role"] == "assistant":
            _, close_col = st.columns([9, 1])
            with close_col:
                if st.button(
                    "✕",
                    key=f"yt_close_{pair_index}_{i}",
                    help="Diese Unterhaltung entfernen",
                ):
                    st.session_state[STATE_DELETE] = i
                    st.rerun()
            pair_index += 1

    # ── Neue Nachricht verarbeiten ────────────────────────────────────────
    if user_input:
        st.session_state[STATE_MESSAGES].append({
            "role": "user",
            "content": user_input,
        })
        with st.chat_message("user"):
            st.markdown(user_input)

        api_messages = [
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state[STATE_MESSAGES]
        ]

        with st.chat_message("assistant"):
            with st.spinner("Denke nach…"):
                response = send_message(system_prompt, api_messages, api_key)

            if response.error:
                st.error(response.error)
                st.session_state[STATE_MESSAGES].append({
                    "role": "assistant",
                    "content": f"⚠️ {response.error}",
                })
                return

            st.markdown(response.text)

            st.session_state[STATE_EXPORT_COUNT] += 1
            idx = st.session_state[STATE_EXPORT_COUNT]

            downloads = []

            try:
                txt_path = export_chat_txt(
                    question=user_input,
                    answer=response.text,
                    run_dir=run_dir,
                    index=idx,
                )
                txt_data = txt_path.read_bytes()
                txt_key = f"yt_chat_dl_txt_{idx}"
                downloads.append({
                    "type": "txt",
                    "data": txt_data,
                    "filename": txt_path.name,
                    "key": txt_key,
                })
                st.download_button(
                    label="📄 Antwort als TXT",
                    data=txt_data,
                    file_name=txt_path.name,
                    mime="text/plain",
                    key=txt_key,
                )
            except Exception as e:
                logger.error("TXT-Export fehlgeschlagen: %s", e)

            table_df = None
            if response.has_table and response.table_rows:
                try:
                    xlsx_path, xlsx_bytes = export_chat_excel(
                        table_rows=response.table_rows,
                        run_dir=run_dir,
                        index=idx,
                    )
                    xlsx_key = f"yt_chat_dl_xlsx_{idx}"
                    downloads.append({
                        "type": "xlsx",
                        "data": xlsx_bytes,
                        "filename": xlsx_path.name,
                        "key": xlsx_key,
                    })
                    st.download_button(
                        label="📊 Tabelle als Excel",
                        data=xlsx_bytes,
                        file_name=xlsx_path.name,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key=xlsx_key,
                    )

                    header = response.table_rows[0]
                    data = response.table_rows[1:]
                    table_df = pd.DataFrame(data, columns=header)
                    st.dataframe(table_df, use_container_width=True)
                except Exception as e:
                    logger.error("Excel-Export fehlgeschlagen: %s", e)

            msg_data = {
                "role": "assistant",
                "content": response.text,
                "downloads": downloads,
            }
            if table_df is not None:
                msg_data["table_df"] = table_df
            st.session_state[STATE_MESSAGES].append(msg_data)
