"""Streamlit UI and testable session/database helpers for the Seed-Bank Assistant."""

from __future__ import annotations

import os
from collections.abc import MutableMapping
from typing import Any

import streamlit as st

from src.contracts import State
from src.database import connect, initialize
from src.memory import (
    ResponderFn,
    append_message,
    context_summary,
    count_user_turns,
    new_session,
    new_state,
    reset_state,
    run_turn,
)

DEFAULT_DB_PATH = "seedbank.db"

WELCOME_MESSAGE = (
    "Welcome to the Group 38 Botanical Seed-Bank Accession & Viability-Trial "
    "Coordinator. Ask to register a lot, inspect lot details, record storage "
    "conditions, update lot status, or start a viability trial."
)

SAMPLE_PROMPTS: list[tuple[str, str]] = [
    (
        "Register lot",
        "register lot SL001 accession ACC-001 species Oryza sativa quantity 200 seeds",
    ),
    ("Get lot", "get lot SL001"),
    (
        "Record storage",
        "record storage for SL001 temperature 4.0 humidity 35 notes Cold vault A",
    ),
    ("Update status", "update status of SL001 to COMPROMISED"),
    ("Start trial", "start trial for SL001"),
    ("Follow-up (sample size)", "sample size 25"),
]


def init_session_state(
    session_state: MutableMapping[str, Any],
    welcome: bool = True,
) -> None:
    """Ensure isolated state, messages, and session_id exist in session_state."""
    fresh = new_session()

    if "session_id" not in session_state or not session_state["session_id"]:
        session_state["session_id"] = fresh.session_id

    if "state" not in session_state or not isinstance(session_state["state"], State):
        session_state["state"] = new_state()

    if "messages" not in session_state or not isinstance(
        session_state["messages"], list
    ):
        session_state["messages"] = []

    if welcome and not session_state["messages"]:
        append_message(session_state["messages"], "assistant", WELCOME_MESSAGE)


def reset_session_state(
    session_state: MutableMapping[str, Any],
    welcome: bool = True,
) -> None:
    """Reset active conversation state and clear message history."""
    if "state" in session_state and isinstance(session_state["state"], State):
        reset_state(session_state["state"])
    else:
        session_state["state"] = new_state()

    if "messages" in session_state and isinstance(session_state["messages"], list):
        session_state["messages"].clear()
    else:
        session_state["messages"] = []

    if "session_id" not in session_state or not session_state["session_id"]:
        session_state["session_id"] = new_session().session_id

    if welcome:
        append_message(session_state["messages"], "assistant", WELCOME_MESSAGE)


def submit_prompt(
    prompt: str,
    session_state: MutableMapping[str, Any],
    db_path: str = DEFAULT_DB_PATH,
    responder: ResponderFn | None = None,
) -> str:
    """Execute one conversational turn safely against SQLite and update history."""
    init_session_state(session_state, welcome=False)

    if prompt is None or not isinstance(prompt, str) or not prompt.strip():
        return run_turn(
            prompt,
            session_state["state"],
            None,
            history=session_state["messages"],
            responder=responder,
        )

    db = None
    try:
        db = connect(db_path)
        initialize(db)
        return run_turn(
            prompt,
            session_state["state"],
            db,
            history=session_state["messages"],
            responder=responder,
        )
    except Exception as exc:
        cleaned = prompt.strip()
        error_reply = (
            f"Database error ({exc.__class__.__name__}): unable to process your "
            "request safely. No changes were confirmed."
        )
        append_message(session_state["messages"], "user", cleaned)
        append_message(session_state["messages"], "assistant", error_reply)
        return error_reply
    finally:
        if db is not None:
            db.close()


def fetch_db_snapshot(
    db_path: str = DEFAULT_DB_PATH,
) -> dict[str, list[dict[str, Any]]]:
    """Return read-only rows for seed_lots, storage_history, and viability_trials."""
    db = None
    try:
        db = connect(db_path)
        initialize(db)

        seed_lots = [
            dict(row)
            for row in db.execute(
                "SELECT lot_id, accession_id, species, quantity, status, "
                "created_at, updated_at FROM seed_lots ORDER BY lot_id ASC"
            ).fetchall()
        ]
        storage_history = [
            dict(row)
            for row in db.execute(
                "SELECT storage_id, lot_id, temperature, humidity, recorded_at, notes "
                "FROM storage_history ORDER BY storage_id DESC"
            ).fetchall()
        ]
        viability_trials = [
            dict(row)
            for row in db.execute(
                "SELECT trial_id, lot_id, sample_size, status, created_at "
                "FROM viability_trials ORDER BY trial_id DESC"
            ).fetchall()
        ]

        return {
            "seed_lots": seed_lots,
            "storage_history": storage_history,
            "viability_trials": viability_trials,
        }
    finally:
        if db is not None:
            db.close()


def _render_sidebar(db_path: str) -> None:
    """Render active context summary, reset control, and sample prompt buttons."""
    summary = context_summary(st.session_state["state"])
    turn_count = count_user_turns(st.session_state["messages"])

    with st.sidebar:
        st.header("Active Context")
        st.text(f"Active Lot ID: {summary['lot_id'] or 'None'}")
        st.text(f"Pending Operation: {summary['pending_intent'] or 'None'}")

        if summary["pending_slots"]:
            st.caption("Collected Slots")
            st.json(summary["pending_slots"])

        st.text(f"Turn Count: {turn_count}")
        st.text(f"Session ID: {st.session_state['session_id']}")

        if st.button("Reset Conversation", use_container_width=True):
            reset_session_state(st.session_state, welcome=True)
            st.rerun()

        st.divider()
        st.subheader("Sample Prompts")
        for idx, (label, sample_text) in enumerate(SAMPLE_PROMPTS):
            if st.button(label, key=f"sample_prompt_{idx}", use_container_width=True):
                submit_prompt(sample_text, st.session_state, db_path=db_path)
                st.rerun()


def _render_chat_tab(db_path: str) -> None:
    """Render conversation history and the chat input box."""
    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    if prompt := st.chat_input("Enter a seed-bank request"):
        submit_prompt(prompt, st.session_state, db_path=db_path)
        st.rerun()


def _render_database_tab(db_path: str) -> None:
    """Render read-only tables for seed lots, storage history, and trials."""
    try:
        snapshot = fetch_db_snapshot(db_path=db_path)
    except Exception as exc:
        st.error(
            f"Unable to read database records ({exc.__class__.__name__}). "
            "No records were modified."
        )
        return

    sections = (
        ("Seed Lots", "seed_lots"),
        ("Storage History", "storage_history"),
        ("Viability Trials", "viability_trials"),
    )
    for title, key in sections:
        rows = snapshot[key]
        st.subheader(title)
        st.caption(f"Records: {len(rows)}")
        if rows:
            st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info(f"No {title.lower()} recorded yet.")


def render_app(db_path: str | None = None) -> None:
    """Render the complete Streamlit application."""
    active_db_path = db_path or os.environ.get("SEEDBANK_DB_PATH", DEFAULT_DB_PATH)
    st.set_page_config(
        page_title="Group 38 Seed-Bank Assistant",
        page_icon="🌱",
        layout="wide",
    )
    init_session_state(st.session_state, welcome=True)

   
    st.title("🌱 SeedKeeper")
    st.caption("Your intelligent seed-bank assistant")
    st.caption("Group 38 | BITS Pilani | Conversational AI | Phase I")
    st.info(
        "Synthetic data only. Failed or unsupported requests are reported "
        "explicitly without fabricating success or mutating records."
    )

    _render_sidebar(db_path=active_db_path)

    chat_tab, db_tab = st.tabs(["Chat Assistant", "Database Records"])
    with chat_tab:
        _render_chat_tab(db_path=active_db_path)
    with db_tab:
        _render_database_tab(db_path=active_db_path)


if __name__ == "__main__":
    render_app()
