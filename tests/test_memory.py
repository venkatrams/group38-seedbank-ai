"""Comprehensive unit and UI tests for memory, CLI, and Streamlit app."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import app
import cli
from src.contracts import Intent, State
from src.database import connect, initialize
from src.memory import (
    EMPTY_INPUT_PROMPT,
    append_message,
    clear_pending,
    context_summary,
    count_user_turns,
    new_session,
    new_state,
    remember_lot,
    reset_session,
    reset_state,
    run_turn,
    set_pending,
)

APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")


def _mock_orchestrator(text: str, state: State, db) -> str:
    """Mimic Venkat's orchestrator state transitions for multi-turn tests."""
    lowered = text.lower().strip()
    if lowered.startswith("start trial"):
        parts = text.split()
        lot_id = parts[-1] if len(parts) >= 3 and parts[-1].startswith("SL") else state.lot_id
        if not lot_id:
            state.pending = Intent("start_trial", {})
            return "Please provide: lot_id, sample_size"
        state.pending = Intent("start_trial", {"lot_id": lot_id})
        return "Please provide: sample_size"

    if state.pending and state.pending.name == "start_trial":
        digits = "".join(ch for ch in lowered if ch.isdigit())
        if not digits:
            return "Please provide: sample_size"
        lot_id = state.pending.slots.get("lot_id") or state.lot_id
        state.pending = None
        state.lot_id = lot_id
        return f"Started trial for {lot_id} with sample size {digits}."

    if lowered.startswith("get lot"):
        lot_id = text.split()[-1]
        state.lot_id = lot_id
        return f"Lot {lot_id}: ACTIVE."

    return "Sorry, I could not understand your request."


class MemoryTests(unittest.TestCase):
    """Tests for src/memory.py session isolation, context, and turn safety."""

    def test_new_state_and_session_isolation(self) -> None:
        s1 = new_session()
        s2 = new_session("custom-session")

        self.assertNotEqual(s1.session_id, s2.session_id)
        self.assertEqual(s2.session_id, "custom-session")
        self.assertIsNot(s1.state, s2.state)
        self.assertIsNot(s1.history, s2.history)

        remember_lot(s1.state, "SL001")
        set_pending(s1.state, Intent("start_trial", {"lot_id": "SL001"}))
        s1.add_message("user", "start trial SL001")

        self.assertIsNone(s2.state.lot_id)
        self.assertIsNone(s2.state.pending)
        self.assertEqual(s2.history, [])

        raw_a = new_state()
        raw_b = new_state()
        raw_a.lot_id = "SL999"
        self.assertIsNone(raw_b.lot_id)

    def test_reset_state_and_session(self) -> None:
        session = new_session("sess-1")
        remember_lot(session.state, "SL002")
        set_pending(session.state, Intent("update_status", {"lot_id": "SL002"}))
        session.add_message("user", "update SL002")
        session.add_message("assistant", "Please provide: status")

        reset_session(session)
        self.assertIsNone(session.state.lot_id)
        self.assertIsNone(session.state.pending)
        self.assertEqual(session.history, [])
        self.assertEqual(session.session_id, "sess-1")

        state = new_state()
        state.lot_id = "SL003"
        state.pending = Intent("get_lot", {})
        reset_state(state)
        self.assertIsNone(state.lot_id)
        self.assertIsNone(state.pending)

    def test_append_message_validation_and_trimming(self) -> None:
        history: list[dict[str, str]] = []
        with self.assertRaises(ValueError):
            append_message(history, "system", "not allowed")

        append_message(history, "user", "   ")
        append_message(history, "assistant", None)  # type: ignore[arg-type]
        self.assertEqual(history, [])

        append_message(history, "user", "  hello  ")
        append_message(history, "assistant", "hi there")
        append_message(history, "user", "status?", max_messages=2)
        self.assertEqual(
            history,
            [
                {"role": "assistant", "content": "hi there"},
                {"role": "user", "content": "status?"},
            ],
        )

    def test_context_helpers_and_summary(self) -> None:
        state = new_state()
        remember_lot(state, "  SL010  ")
        self.assertEqual(state.lot_id, "SL010")

        set_pending(state, Intent("record_storage", {"lot_id": "SL010", "temperature": 4.0}))
        summary = context_summary(state)
        self.assertEqual(summary["lot_id"], "SL010")
        self.assertEqual(summary["pending_intent"], "record_storage")
        self.assertEqual(summary["pending_slots"], {"lot_id": "SL010", "temperature": 4.0})

        # Summary slot dict must not alias internal state slots.
        summary["pending_slots"]["temperature"] = 99.0
        self.assertEqual(state.pending.slots["temperature"], 4.0)

        clear_pending(state)
        self.assertIsNone(state.pending)
        remember_lot(state, "   ")
        self.assertIsNone(state.lot_id)

        with self.assertRaises(TypeError):
            set_pending(state, "not-an-intent")  # type: ignore[arg-type]

    def test_run_turn_blank_multiturn_and_exception_recovery(self) -> None:
        session = new_session()
        with connect(":memory:") as db:
            initialize(db)

            called = False

            def should_not_run(text: str, state: State, conn) -> str:
                nonlocal called
                called = True
                return "unexpected"

            blank_reply = run_turn("   ", session.state, db, history=session.history, responder=should_not_run)
            self.assertEqual(blank_reply, EMPTY_INPUT_PROMPT)
            self.assertFalse(called)
            self.assertEqual(session.history, [])

            # Multi-turn flow mimicking orchestrator pending slot completion
            r1 = run_turn("start trial SL001", session.state, db, history=session.history, responder=_mock_orchestrator)
            self.assertEqual(r1, "Please provide: sample_size")
            self.assertEqual(session.state.pending.name, "start_trial")

            r2 = run_turn("sample size 25", session.state, db, history=session.history, responder=_mock_orchestrator)
            self.assertIn("Started trial for SL001 with sample size 25", r2)
            self.assertIsNone(session.state.pending)
            self.assertEqual(session.state.lot_id, "SL001")
            self.assertEqual(session.turn_count(), 2)

            # Exception recovery must never claim success
            def failing_responder(text: str, state: State, conn) -> str:
                raise RuntimeError("boom")

            err_reply = run_turn("get lot SL001", session.state, db, history=session.history, responder=failing_responder)
            self.assertIn("Request failed", err_reply)
            self.assertNotIn("success", err_reply.lower())
            self.assertEqual(session.turn_count(), 3)

    def test_run_turn_none_and_empty_responder_replies(self) -> None:
        session = new_session()
        with connect(":memory:") as db:
            initialize(db)

            none_reply = run_turn(
                None,  # type: ignore[arg-type]
                session.state,
                db,
                history=session.history,
                responder=_mock_orchestrator,
            )
            self.assertEqual(none_reply, EMPTY_INPUT_PROMPT)
            self.assertEqual(session.history, [])

            empty_reply = run_turn(
                "get lot SL001",
                session.state,
                db,
                history=session.history,
                responder=lambda _t, _s, _d: "",
            )
            self.assertIn("Request failed", empty_reply)
            self.assertNotIn("success", empty_reply.lower())

            none_resp_reply = run_turn(
                "get lot SL001",
                session.state,
                db,
                history=session.history,
                responder=lambda _t, _s, _d: None,  # type: ignore[arg-type,return-value]
            )
            self.assertIn("Request failed", none_resp_reply)
            self.assertEqual(count_user_turns(session.history), 2)


class CliTests(unittest.TestCase):
    """Tests for cli.py interactive commands, multi-turn, and EOF handling."""

    def test_cli_commands_multiturn_and_exit(self) -> None:
        inputs = iter(
            [
                "help",
                "get lot SL001",
                "start trial SL001",
                "context",
                "25",
                "history",
                "reset",
                "context",
                "exit",
            ]
        )
        outputs: list[str] = []

        cli.main(
            db_path=":memory:",
            responder=_mock_orchestrator,
            input_fn=lambda _prompt: next(inputs),
            output_fn=outputs.append,
        )

        joined = "\n".join(outputs)
        self.assertIn("Available commands:", joined)
        self.assertIn("Assistant: Lot SL001: ACTIVE.", joined)
        self.assertIn("Pending Intent: start_trial", joined)
        self.assertIn("Started trial for SL001 with sample size 25.", joined)
        self.assertIn("1. You: get lot SL001", joined)
        self.assertIn("Session reset.", joined)
        self.assertIn("Active Lot ID: None", joined)
        self.assertIn("Goodbye.", joined)

    def test_cli_handles_eof_gracefully(self) -> None:
        outputs: list[str] = []

        def raise_eof(_prompt: str) -> str:
            raise EOFError

        cli.main(
            db_path=":memory:",
            responder=_mock_orchestrator,
            input_fn=raise_eof,
            output_fn=outputs.append,
        )

        self.assertTrue(any("Goodbye." in line for line in outputs))


class AppHelperAndUiTests(unittest.TestCase):
    """Tests for app.py helpers and Streamlit AppTest execution."""

    def test_session_helpers_and_db_snapshot_with_temp_db(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test_seedbank.db")
            session_state: dict[str, object] = {}

            app.init_session_state(session_state, welcome=True)
            self.assertIsInstance(session_state["state"], State)
            self.assertEqual(len(session_state["messages"]), 1)
            self.assertTrue(session_state["session_id"])

            # Empty DB snapshot returns empty lists for all three tables
            empty_snap = app.fetch_db_snapshot(db_path=db_path)
            self.assertEqual(empty_snap["seed_lots"], [])
            self.assertEqual(empty_snap["storage_history"], [])
            self.assertEqual(empty_snap["viability_trials"], [])

            # Blank prompt should not call responder or append messages
            blank_reply = app.submit_prompt("   ", session_state, db_path=db_path, responder=_mock_orchestrator)
            self.assertEqual(blank_reply, EMPTY_INPUT_PROMPT)
            self.assertEqual(len(session_state["messages"]), 1)

            # Valid prompt + multi-turn context retention
            reply1 = app.submit_prompt("start trial SL005", session_state, db_path=db_path, responder=_mock_orchestrator)
            self.assertEqual(reply1, "Please provide: sample_size")
            reply2 = app.submit_prompt("30", session_state, db_path=db_path, responder=_mock_orchestrator)
            self.assertIn("SL005", reply2)
            self.assertEqual(session_state["state"].lot_id, "SL005")

            # Seed synthetic rows directly to verify read-only snapshot retrieval
            db = connect(db_path)
            try:
                initialize(db)
                db.execute(
                    "INSERT INTO seed_lots(lot_id, accession_id, species, quantity, status) "
                    "VALUES (?, ?, ?, ?, ?)",
                    ("SL005", "ACC-005", "Zea mays", 150, "ACTIVE"),
                )
                db.execute(
                    "INSERT INTO storage_history(lot_id, temperature, humidity, notes) "
                    "VALUES (?, ?, ?, ?)",
                    ("SL005", 4.0, 35.0, "Vault B"),
                )
                db.execute(
                    "INSERT INTO viability_trials(lot_id, sample_size, status) "
                    "VALUES (?, ?, ?)",
                    ("SL005", 30, "INITIATED"),
                )
                db.commit()
            finally:
                db.close()

            snap = app.fetch_db_snapshot(db_path=db_path)
            self.assertEqual(len(snap["seed_lots"]), 1)
            self.assertEqual(snap["seed_lots"][0]["lot_id"], "SL005")
            self.assertEqual(len(snap["storage_history"]), 1)
            self.assertEqual(len(snap["viability_trials"]), 1)

            # Reset clears state and restores only the welcome message
            app.reset_session_state(session_state, welcome=True)
            self.assertIsNone(session_state["state"].lot_id)
            self.assertIsNone(session_state["state"].pending)
            self.assertEqual(len(session_state["messages"]), 1)

    def test_submit_prompt_db_failure_returns_safe_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_db_path = str(Path(tmpdir) / "nonexistent_dir" / "seedbank.db")
            session_state: dict[str, object] = {}

            reply = app.submit_prompt(
                "get lot SL001",
                session_state,
                db_path=bad_db_path,
                responder=_mock_orchestrator,
            )
            self.assertIn("Database error", reply)
            self.assertNotIn("success", reply.lower())
            self.assertEqual(len(session_state["messages"]), 2)
            self.assertEqual(session_state["messages"][0]["role"], "user")
            self.assertEqual(session_state["messages"][1]["role"], "assistant")

    def test_fetch_db_snapshot_populated_multiple_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "populated.db")
            db = connect(db_path)
            try:
                initialize(db)
                db.execute(
                    "INSERT INTO seed_lots(lot_id, accession_id, species, quantity, status) "
                    "VALUES (?, ?, ?, ?, ?)",
                    ("SL002", "ACC-002", "Triticum aestivum", 300, "ACTIVE"),
                )
                db.execute(
                    "INSERT INTO seed_lots(lot_id, accession_id, species, quantity, status) "
                    "VALUES (?, ?, ?, ?, ?)",
                    ("SL001", "ACC-001", "Oryza sativa", 120, "COMPROMISED"),
                )
                db.execute(
                    "INSERT INTO storage_history(lot_id, temperature, humidity, notes) "
                    "VALUES (?, ?, ?, ?)",
                    ("SL001", 4.0, 32.5, "Vault A"),
                )
                db.execute(
                    "INSERT INTO storage_history(lot_id, temperature, humidity, notes) "
                    "VALUES (?, ?, ?, ?)",
                    ("SL002", 5.5, 40.0, "Vault B"),
                )
                db.execute(
                    "INSERT INTO viability_trials(lot_id, sample_size, status) "
                    "VALUES (?, ?, ?)",
                    ("SL002", 25, "INITIATED"),
                )
                db.execute(
                    "INSERT INTO viability_trials(lot_id, sample_size, status) "
                    "VALUES (?, ?, ?)",
                    ("SL002", 40, "INITIATED"),
                )
                db.commit()
            finally:
                db.close()

            snap = app.fetch_db_snapshot(db_path=db_path)
            self.assertEqual([row["lot_id"] for row in snap["seed_lots"]], ["SL001", "SL002"])
            self.assertEqual(snap["seed_lots"][0]["status"], "COMPROMISED")
            self.assertEqual(len(snap["storage_history"]), 2)
            self.assertEqual(snap["storage_history"][0]["lot_id"], "SL002")
            self.assertEqual(len(snap["viability_trials"]), 2)
            self.assertEqual(snap["viability_trials"][0]["sample_size"], 40)

    def test_streamlit_apptest_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "apptest_seedbank.db")
            with patch.dict(os.environ, {"SEEDBANK_DB_PATH": db_path}):
                at = AppTest.from_file(APP_PATH, default_timeout=15).run()
                self.assertEqual(len(at.exception), 0)
                self.assertEqual(len(at.chat_message), 1)

                # Submit chat input
                at.chat_input[0].set_value("get lot SL001").run()
                self.assertEqual(len(at.exception), 0)
                self.assertEqual(len(at.chat_message), 3)

                # Click sample prompt button (index 1: Register lot; index 0 is Reset Conversation)
                at.sidebar.button[1].click().run()
                self.assertEqual(len(at.exception), 0)
                self.assertEqual(len(at.chat_message), 5)

                # Click Reset Conversation button
                at.sidebar.button[0].click().run()
                self.assertEqual(len(at.exception), 0)
                self.assertEqual(len(at.chat_message), 1)
                self.assertTrue(Path(db_path).exists())

    def test_streamlit_apptest_session_isolation(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "apptest_isolated.db")
            with patch.dict(os.environ, {"SEEDBANK_DB_PATH": db_path}):
                tab_one = AppTest.from_file(APP_PATH, default_timeout=15).run()
                tab_two = AppTest.from_file(APP_PATH, default_timeout=15).run()

                self.assertNotEqual(
                    tab_one.session_state["session_id"],
                    tab_two.session_state["session_id"],
                )

                tab_one.chat_input[0].set_value("get lot SL001").run()
                tab_two.run()

                self.assertEqual(len(tab_one.chat_message), 3)
                self.assertEqual(len(tab_two.chat_message), 1)
                self.assertEqual(tab_two.session_state["messages"][0]["role"], "assistant")


if __name__ == "__main__":
    unittest.main()
