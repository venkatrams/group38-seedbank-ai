"""Command-line fallback interface for the Group 38 Seed-Bank Assistant."""

from __future__ import annotations

from typing import Callable

from src.database import connect, initialize
from src.memory import (
    SessionMemory,
    context_summary,
    new_session,
    reset_session,
    run_turn,
)

HELP_TEXT = (
    "Available commands:\n"
    "  help, /help       Show available commands and sample requests\n"
    "  context, /context Show active lot ID, pending intent/slots, and turn count\n"
    "  history, /history Show conversation history\n"
    "  reset, /reset     Reset conversation state and clear history\n"
    "  exit, quit        Exit the CLI\n"
    "\n"
    "Sample requests (synthetic data only):\n"
    "  register lot SL001 accession ACC-001 species Oryza sativa quantity 200 seeds\n"
    "  get lot SL001\n"
    "  record storage for SL001 temperature 4.0 humidity 35\n"
    "  update status of SL001 to COMPROMISED\n"
    "  start trial for SL001 sample size 25"
)


def _format_context(session: SessionMemory) -> str:
    """Format active session state and turn count for CLI output."""
    summary = context_summary(session.state)
    pending_intent = summary["pending_intent"] or "None"
    pending_slots = summary["pending_slots"] or {}
    lot_id = summary["lot_id"] or "None"
    return (
        f"Session ID: {session.session_id}\n"
        f"Active Lot ID: {lot_id}\n"
        f"Pending Intent: {pending_intent}\n"
        f"Pending Slots: {pending_slots}\n"
        f"Turn Count: {session.turn_count()}"
    )


def _format_history(session: SessionMemory) -> str:
    """Format recorded conversation messages for CLI output."""
    if not session.history:
        return "No conversation history yet."

    lines = []
    for idx, msg in enumerate(session.history, start=1):
        speaker = "You" if msg["role"] == "user" else "Assistant"
        lines.append(f"{idx}. {speaker}: {msg['content']}")
    return "\n".join(lines)


def handle_command(
    text: str,
    session: SessionMemory,
    output_fn: Callable[[str], None] = print,
) -> tuple[bool, bool]:
    """Handle built-in CLI commands; return (handled, should_exit)."""
    command = text.strip().lower()

    if command in {"exit", "quit", "/exit", "/quit"}:
        output_fn("Goodbye.")
        return True, True

    if command in {"help", "/help"}:
        output_fn(HELP_TEXT)
        return True, False

    if command in {"reset", "/reset"}:
        reset_session(session)
        output_fn("Session reset. Active lot, pending operation, and history cleared.")
        return True, False

    if command in {"context", "/context"}:
        output_fn(_format_context(session))
        return True, False

    if command in {"history", "/history"}:
        output_fn(_format_history(session))
        return True, False

    return False, False


def main(
    db_path: str = "seedbank.db",
    responder=None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> None:
    """Run the interactive CLI loop with guaranteed SQLite cleanup."""
    session = new_session()
    db = None

    try:
        db = connect(db_path)
        initialize(db)
        output_fn(
            "Group 38 Seed-Bank Assistant (synthetic data only). "
            "Type 'help' for commands or 'exit' to quit."
        )

        while True:
            try:
                raw_text = input_fn("You: ")
            except (EOFError, KeyboardInterrupt):
                output_fn("\nGoodbye.")
                break

            handled, should_exit = handle_command(raw_text, session, output_fn=output_fn)
            if should_exit:
                break
            if handled:
                continue

            reply = run_turn(
                raw_text,
                session.state,
                db,
                history=session.history,
                responder=responder,
            )
            output_fn(f"Assistant: {reply}")
    finally:
        if db is not None:
            db.close()


if __name__ == "__main__":
    main()
