"""
Group 38 – Botanical Seed-Bank Accession and Viability-Trial Coordinator
Phase I reference implementation.

Run:
  pip install -r requirements.txt
  streamlit run src/app.py

The business logic is standard-library Python + SQLite. Streamlit is the UI.
All dates are ISO YYYY-MM-DD. This prototype uses synthetic/demo records.
"""
from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parents[1] / "seedbank.db"
VALID_STATUSES = {"ACTIVE", "SUPERSEDED", "COMPROMISED"}
LOT_PATTERN = re.compile(r"\bLOT[-_][A-Z0-9][A-Z0-9_-]*\b", re.I)


class SeedBankError(Exception):
    """Expected business-rule or validation error shown safely to the user."""



@contextmanager
def connect(db_path: Optional[Path] = None):
    conn = sqlite3.connect(str(db_path or DB_PATH))
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")

        with conn:
            yield conn
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None):
    with connect(db_path) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS seed_lots (
            lot_id TEXT PRIMARY KEY,
            species TEXT NOT NULL,
            accession_no TEXT NOT NULL,
            received_date TEXT NOT NULL,
            quantity_g REAL NOT NULL CHECK(quantity_g > 0),
            min_temp_c REAL NOT NULL,
            max_temp_c REAL NOT NULL,
            max_humidity_pct REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'ACTIVE'
              CHECK(status IN ('ACTIVE','SUPERSEDED','COMPROMISED')),
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS storage_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            lot_id TEXT NOT NULL REFERENCES seed_lots(lot_id),
            logged_at TEXT NOT NULL,
            temperature_c REAL NOT NULL,
            humidity_pct REAL NOT NULL,
            within_limits INTEGER NOT NULL,
            notes TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS viability_trials (
            trial_id INTEGER PRIMARY KEY AUTOINCREMENT,
            lot_id TEXT NOT NULL REFERENCES seed_lots(lot_id),
            trial_date TEXT NOT NULL,
            protocol TEXT NOT NULL,
            sample_size INTEGER NOT NULL CHECK(sample_size > 0),
            result_pct REAL CHECK(result_pct IS NULL OR
                                  (result_pct >= 0 AND result_pct <= 100)),
            status TEXT NOT NULL DEFAULT 'PLANNED'
              CHECK(status IN ('PLANNED','COMPLETED','CANCELLED')),
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_storage_lot_time
          ON storage_logs(lot_id, logged_at);
        CREATE INDEX IF NOT EXISTS idx_trials_lot_date
          ON viability_trials(lot_id, trial_date);
        """)
    return True


def _iso_date(value, field_name):
    try:
        return date.fromisoformat(str(value)).isoformat()
    except (TypeError, ValueError):
        raise SeedBankError(f"{field_name} must use YYYY-MM-DD format.")


def get_lot(lot_id, db_path=None):
    with connect(db_path) as conn:
        return conn.execute("SELECT * FROM seed_lots WHERE lot_id=?",
                            (lot_id.strip().upper(),)).fetchone()


def list_lots(db_path=None):
    with connect(db_path) as conn:
        return conn.execute(
            "SELECT * FROM seed_lots ORDER BY lot_id").fetchall()


def register_lot(lot_id, species, accession_no, received_date, quantity_g,
                 min_temp_c, max_temp_c, max_humidity_pct, notes="",
                 db_path=None):
    lot_id = str(lot_id).strip().upper()
    species, accession_no = str(species).strip(), str(accession_no).strip()
    if not re.fullmatch(r"LOT[-_][A-Z0-9][A-Z0-9_-]*", lot_id):
        raise SeedBankError("Lot ID must look like LOT-001.")
    if not species or not accession_no:
        raise SeedBankError("Species and accession number are required.")
    received_date = _iso_date(received_date, "Received date")
    try:
        quantity_g, min_temp_c = float(quantity_g), float(min_temp_c)
        max_temp_c, max_humidity_pct = float(max_temp_c), float(max_humidity_pct)
    except (TypeError, ValueError):
        raise SeedBankError("Quantity and storage limits must be numeric.")
    if quantity_g <= 0:
        raise SeedBankError("Quantity must be greater than zero.")
    if min_temp_c >= max_temp_c:
        raise SeedBankError("Minimum temperature must be below maximum.")
    if not 0 <= max_humidity_pct <= 100:
        raise SeedBankError("Maximum humidity must be between 0 and 100.")
    try:
        with connect(db_path) as conn:
            conn.execute("""
              INSERT INTO seed_lots
              (lot_id,species,accession_no,received_date,quantity_g,
               min_temp_c,max_temp_c,max_humidity_pct,notes,created_at)
              VALUES (?,?,?,?,?,?,?,?,?,?)
            """, (lot_id, species, accession_no, received_date, quantity_g,
                  min_temp_c, max_temp_c, max_humidity_pct, str(notes).strip(),
                  datetime.now().isoformat(timespec="seconds")))
    except sqlite3.IntegrityError as exc:
        raise SeedBankError(f"Could not register lot. Lot ID may already exist. ({exc})")
    return {"status": "SUCCESS", "message": f"Lot {lot_id} registered.",
            "lot_id": lot_id}


def set_lot_status(lot_id, status, db_path=None):
    lot_id, status = lot_id.strip().upper(), status.strip().upper()
    if status not in VALID_STATUSES:
        raise SeedBankError("Status must be ACTIVE, SUPERSEDED or COMPROMISED.")
    with connect(db_path) as conn:
        cur = conn.execute("UPDATE seed_lots SET status=? WHERE lot_id=?",
                           (status, lot_id))
        if cur.rowcount != 1:
            raise SeedBankError(f"Lot {lot_id} was not found.")
    return {"status": "SUCCESS", "message": f"Lot {lot_id} marked {status}."}


def record_storage(lot_id, temperature_c, humidity_pct, notes="",
                   logged_at=None, db_path=None):
    lot_id = lot_id.strip().upper()
    lot = get_lot(lot_id, db_path)
    if not lot:
        raise SeedBankError(f"Lot {lot_id} was not found; no reading was saved.")
    try:
        temperature_c, humidity_pct = float(temperature_c), float(humidity_pct)
    except (TypeError, ValueError):
        raise SeedBankError("Temperature and humidity must be numeric.")
    if not 0 <= humidity_pct <= 100:
        raise SeedBankError("Humidity must be between 0 and 100%.")
    logged_at = logged_at or datetime.now().isoformat(timespec="seconds")
    within = (lot["min_temp_c"] <= temperature_c <= lot["max_temp_c"]
              and humidity_pct <= lot["max_humidity_pct"])
    with connect(db_path) as conn:
        conn.execute("""
          INSERT INTO storage_logs
          (lot_id,logged_at,temperature_c,humidity_pct,within_limits,notes)
          VALUES (?,?,?,?,?,?)
        """, (lot_id, logged_at, temperature_c, humidity_pct, int(within),
              str(notes).strip()))
        # A breach permanently flags the lot until an authorized review changes it.
        if not within and lot["status"] == "ACTIVE":
            conn.execute("UPDATE seed_lots SET status='COMPROMISED' WHERE lot_id=?",
                         (lot_id,))
    if not within:
        return {"status": "SUCCESS", "message":
                f"Reading saved. ALERT: lot {lot_id} is now COMPROMISED because "
                "the reading exceeded its registered storage limits.",
                "within_limits": False}
    return {"status": "SUCCESS", "message":
            f"Reading saved for {lot_id}; it is within registered limits.",
            "within_limits": True}


def storage_history(lot_id, db_path=None):
    with connect(db_path) as conn:
        return conn.execute("""
          SELECT * FROM storage_logs WHERE lot_id=?
          ORDER BY logged_at DESC, log_id DESC
        """, (lot_id.strip().upper(),)).fetchall()


def trial_block_reason(lot_id, db_path=None):
    lot_id = lot_id.strip().upper()
    lot = get_lot(lot_id, db_path)
    if not lot:
        return f"Lot {lot_id} was not found."
    if lot["status"] != "ACTIVE":
        return f"Trial blocked: lot {lot_id} is {lot['status']}."
    # Check all logged readings, not just the latest one.
    with connect(db_path) as conn:
        breach = conn.execute("""
          SELECT COUNT(*) FROM storage_logs
          WHERE lot_id=? AND within_limits=0
        """, (lot_id,)).fetchone()[0]
    if breach:
        return f"Trial blocked: lot {lot_id} has a recorded storage excursion."
    return None


def create_trial(lot_id, trial_date, protocol, sample_size, notes="",
                 db_path=None):
    lot_id = lot_id.strip().upper()
    reason = trial_block_reason(lot_id, db_path)
    if reason:
        raise SeedBankError(reason)
    protocol = str(protocol).strip()
    if not protocol:
        raise SeedBankError("Protocol is required.")
    try:
        sample_size = int(sample_size)
    except (TypeError, ValueError):
        raise SeedBankError("Sample size must be a whole number.")
    if sample_size <= 0:
        raise SeedBankError("Sample size must be greater than zero.")
    trial_date = _iso_date(trial_date, "Trial date")
    with connect(db_path) as conn:
        cur = conn.execute("""
          INSERT INTO viability_trials
          (lot_id,trial_date,protocol,sample_size,notes,created_at)
          VALUES (?,?,?,?,?,?)
        """, (lot_id, trial_date, protocol, sample_size, str(notes).strip(),
              datetime.now().isoformat(timespec="seconds")))
        trial_id = cur.lastrowid
    return {"status": "SUCCESS", "message":
            f"Viability trial {trial_id} was saved as PLANNED for lot {lot_id}.",
            "trial_id": trial_id}


def complete_trial(trial_id, result_pct, notes="", db_path=None):
    try:
        result_pct = float(result_pct)
        trial_id = int(trial_id)
    except (TypeError, ValueError):
        raise SeedBankError("Trial ID and viability result must be numeric.")
    if not 0 <= result_pct <= 100:
        raise SeedBankError("Viability result must be between 0 and 100%.")
    with connect(db_path) as conn:
        cur = conn.execute("""
          UPDATE viability_trials SET result_pct=?, status='COMPLETED', notes=?
          WHERE trial_id=? AND status='PLANNED'
        """, (result_pct, str(notes).strip(), trial_id))
        if cur.rowcount != 1:
            raise SeedBankError("Planned trial not found; no result was saved.")
    return {"status": "SUCCESS",
            "message": f"Trial {trial_id} completed with viability {result_pct}%."}


def list_trials(lot_id=None, db_path=None):
    with connect(db_path) as conn:
        if lot_id:
            return conn.execute("""
              SELECT * FROM viability_trials WHERE lot_id=?
              ORDER BY trial_date DESC, trial_id DESC
            """, (lot_id.strip().upper(),)).fetchall()
        return conn.execute("""
          SELECT * FROM viability_trials ORDER BY trial_date DESC, trial_id DESC
        """).fetchall()


@dataclass
class ConversationState:
    last_lot_id: Optional[str] = None
    pending_intent: Optional[str] = None


def respond(message, state: ConversationState, db_path=None):
    """Deterministic intent/dialogue manager; returns truthful tool outcomes."""
    message = str(message or "").strip()
    if not message:
        return "Please enter a request. Nothing was changed."
    low = message.lower()
    if low in {"help", "options", "what can you do"}:
        return ("I can register/check lots, record storage readings, show storage "
                "history, check trial eligibility, plan trials and list trials. "
                "Example: 'check lot LOT-001'.")
    match = LOT_PATTERN.search(message)
    lot_id = match.group(0).upper() if match else state.last_lot_id

    if any(w in low for w in ("register", "add a lot", "new lot")):
        return ("To register a lot, use the Register lot form. Required fields: "
                "lot ID, species, accession number, received date, quantity and "
                "storage limits. No record has been created from this chat message.")
    if any(w in low for w in ("history", "storage log", "readings")):
        if not lot_id:
            state.pending_intent = "history"
            return "Which lot's storage history should I show? Please provide its lot ID."
        if not get_lot(lot_id, db_path):
            return f"I couldn't find {lot_id}. Please check the lot ID; no data changed."
        state.last_lot_id = lot_id
        rows = storage_history(lot_id, db_path)
        if not rows:
            return f"No storage readings are recorded for {lot_id}."
        latest = rows[0]
        return (f"{lot_id}: {len(rows)} reading(s). Latest: "
                f"{latest['temperature_c']} °C and {latest['humidity_pct']}% RH "
                f"at {latest['logged_at']}.")
    if any(w in low for w in ("trial", "viability")) and any(
            w in low for w in ("plan", "create", "eligible", "schedule", "can i")):
        if not lot_id:
            state.pending_intent = "trial_check"
            return "Which lot should I check for a viability trial? Please provide its lot ID."
        reason = trial_block_reason(lot_id, db_path)
        if not get_lot(lot_id, db_path):
            return reason + " No trial was created."
        state.last_lot_id = lot_id
        if reason:
            return reason + " No trial was created."
        return (f"Lot {lot_id} is eligible. This is only an eligibility check; "
                "no trial has been created. Use the Plan trial form to save it.")
    if any(w in low for w in ("list trials", "show trials", "all trials")):
        rows = list_trials(lot_id, db_path)
        return f"Found {len(rows)} trial record(s)." if rows else "No trial records found."
    if any(w in low for w in ("check", "status", "details", "lot")):
        if not lot_id:
            return "Please provide a lot ID, for example: check lot LOT-001."
        lot = get_lot(lot_id, db_path)
        if not lot:
            return f"Lot {lot_id} was not found. No data changed."
        state.last_lot_id = lot_id
        return (f"{lot_id}: {lot['species']}, accession {lot['accession_no']}, "
                f"status {lot['status']}, quantity {lot['quantity_g']} g. "
                f"Storage limits: {lot['min_temp_c']}–{lot['max_temp_c']} °C; "
                f"maximum humidity {lot['max_humidity_pct']}%.")
    return ("I couldn't identify a supported request. Try 'help', 'check lot LOT-001', "
            "'show its storage history', or 'is LOT-001 eligible for a viability trial?'. "
            "No data was changed.")


def run_cli(db_path=None):
    """Simple callable conversational interface for environments without Streamlit."""
    init_db(db_path)
    state = ConversationState()
    print("SeedBank Coordinator. Type help or exit.")
    while True:
        try:
            message = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nSession ended.")
            break
        if message.strip().lower() in {"exit", "quit"}:
            print("Assistant: Session ended.")
            break
        try:
            print("Assistant:", respond(message, state, db_path))
        except SeedBankError as exc:
            print("Assistant: ERROR –", exc)


def main():
    import streamlit as st

    st.set_page_config(page_title="Group 38 SeedBank", page_icon="🌱",
                       layout="wide")
    init_db()
    st.title("🌱 Botanical Seed-Bank Coordinator")
    st.caption("Group 38 | Phase I | SQLite-backed prototype")
    st.warning("Synthetic/demo data only. A storage excursion flags a lot as COMPROMISED; "
               "viability trials are blocked for non-ACTIVE lots.")

    if "chat_state" not in st.session_state:
        st.session_state.chat_state = ConversationState()
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {"role": "assistant", "content": "Hello! Type help to see supported requests."}
        ]

    tabs = st.tabs(["Assistant", "Register lot", "Storage reading",
                    "Plan trial", "Records"])
    with tabs[0]:
        for item in st.session_state.chat_messages:
            with st.chat_message(item["role"]):
                st.write(item["content"])
        prompt = st.chat_input("Ask about a seed lot...")
        if prompt:
            st.session_state.chat_messages.append({"role": "user", "content": prompt})
            try:
                answer = respond(prompt, st.session_state.chat_state)
            except SeedBankError as exc:
                answer = f"ERROR: {exc}. No operation was reported as successful."
            st.session_state.chat_messages.append({"role": "assistant", "content": answer})
            st.rerun()

    with tabs[1]:
        st.subheader("Register seed lot")
        with st.form("register_form"):
            c1, c2 = st.columns(2)
            lot_id = c1.text_input("Lot ID", "LOT-001")
            species = c1.text_input("Species", "Wheat")
            accession = c1.text_input("Accession number", "ACC-WHT-001")
            received = c1.date_input("Received date", value=date.today())
            quantity = c2.number_input("Quantity (g)", min_value=0.1, value=100.0)
            min_t = c2.number_input("Minimum temperature °C", value=2.0)
            max_t = c2.number_input("Maximum temperature °C", value=5.0)
            max_h = c2.number_input("Maximum humidity %", min_value=0.0,
                                    max_value=100.0, value=30.0)
            notes = st.text_input("Notes")
            submitted = st.form_submit_button("Register lot")
        if submitted:
            try:
                result = register_lot(lot_id, species, accession, received,
                                      quantity, min_t, max_t, max_h, notes)
                st.success(result["message"])
            except (SeedBankError, sqlite3.Error) as exc:
                st.error(f"Registration failed: {exc}")

    with tabs[2]:
        st.subheader("Record storage condition")
        lots = [r["lot_id"] for r in list_lots()]
        with st.form("storage_form"):
            selected = st.selectbox("Seed lot", lots if lots else ["No lots registered"])
            temp = st.number_input("Temperature °C", value=3.0)
            humidity = st.number_input("Humidity %", min_value=0.0,
                                       max_value=100.0, value=25.0)
            storage_notes = st.text_input("Observation notes")
            save_storage = st.form_submit_button("Save reading",
                                                 disabled=not lots)
        if save_storage:
            try:
                result = record_storage(selected, temp, humidity, storage_notes)
                if result["within_limits"]:
                    st.success(result["message"])
                else:
                    st.error(result["message"])
            except SeedBankError as exc:
                st.error(f"Reading failed: {exc}")

    with tabs[3]:
        st.subheader("Plan viability trial")
        lots = [r["lot_id"] for r in list_lots()]
        with st.form("trial_form"):
            selected = st.selectbox("Eligible lot", lots if lots else ["No lots registered"])
            trial_day = st.date_input("Trial date", value=date.today())
            protocol = st.text_input("Protocol", "Germination test")
            sample = st.number_input("Sample size", min_value=1, value=50, step=1)
            trial_notes = st.text_input("Trial notes")
            save_trial = st.form_submit_button("Create planned trial",
                                               disabled=not lots)
        if save_trial:
            try:
                result = create_trial(selected, trial_day, protocol, sample,
                                      trial_notes)
                st.success(result["message"])
            except SeedBankError as exc:
                st.error(f"Trial not created: {exc}")

    with tabs[4]:
        st.subheader("Seed-lot records")
        lots = list_lots()
        if lots:
            st.dataframe([dict(r) for r in lots], use_container_width=True)
        else:
            st.info("No seed lots registered yet.")
        st.subheader("Viability trials")
        trials = list_trials()
        if trials:
            st.dataframe([dict(r) for r in trials], use_container_width=True)
        else:
            st.info("No viability trials recorded yet.")


if __name__ == "__main__":
    main()
