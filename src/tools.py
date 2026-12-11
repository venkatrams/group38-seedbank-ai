"""Seed-bank business operations for the integrated Phase I application.

Adapted from the Group 38 reference implementation.
Inventory quantities are measured in individual seeds.
Storage thresholds are synthetic Phase I demonstration values.
"""

import math
import re
import sqlite3

from .contracts import Intent, Result


VALID_STATUSES = {"ACTIVE", "COMPROMISED", "SUPERSEDED"}

# Synthetic demonstration thresholds, not scientific recommendations.
MIN_TEMP = 2.0
MAX_TEMP = 5.0
MAX_HUMIDITY = 30.0

LOT_PATTERN = re.compile(
    r"(?:LOT[-_][A-Z0-9][A-Z0-9_-]*|SL\d+[A-Z0-9_-]*)"
)


class BusinessError(Exception):
    pass


def success(message, **data):
    return Result("success", message, data)


def failure(message):
    return Result("failed", message)


def positive_integer(value, field):
    if isinstance(value, bool):
        raise BusinessError(f"{field} must be a positive whole number.")

    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise BusinessError(f"{field} must be numeric.")

    if (
        not math.isfinite(number)
        or number <= 0
        or not number.is_integer()
        or number > 2**53 - 1
    ):
        raise BusinessError(f"{field} must be a positive whole number.")

    return int(number)


def numeric(value, field):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise BusinessError(f"{field} must be numeric.")

    if not math.isfinite(number):
        raise BusinessError(f"{field} must be finite.")

    return number


def required_text(value, field):
    if value is None or not str(value).strip():
        raise BusinessError(f"{field} is required.")

    return str(value).strip()


def normalize_lot(value):
    lot_id = required_text(value, "Lot ID").upper()

    if not LOT_PATTERN.fullmatch(lot_id):
        raise BusinessError("Invalid lot ID. Use LOT-001 or SL001.")

    return lot_id


def find_lot(db, lot_id):
    row = db.execute(
        "SELECT * FROM seed_lots WHERE lot_id = ?",
        (lot_id,),
    ).fetchone()

    if row is None:
        raise BusinessError(f"Lot {lot_id} was not found.")

    return row


def register(db, slots):
    lot_id = normalize_lot(slots.get("lot_id"))

    accession = required_text(
        slots.get("accession_id"), "Accession ID"
    )

    species = required_text(
        slots.get("species"), "Species"
    )

    quantity = positive_integer(
        slots.get("quantity"), "Quantity"
    )

    with db:
        db.execute(
            """
            INSERT INTO seed_lots
            (lot_id, accession_id, species, quantity)
            VALUES (?, ?, ?, ?)
            """,
            (lot_id, accession, species, quantity),
        )

    return success(
        f"SUCCESS: Lot {lot_id} registered with {quantity} seeds.",
        lot_id=lot_id,
    )


def get_lot(db, slots):
    lot_id = normalize_lot(slots.get("lot_id"))
    row = find_lot(db, lot_id)

    return success(
        f"SUCCESS: {lot_id}: {row['species']}, "
        f"accession {row['accession_id']}, "
        f"status {row['status']}, "
        f"available inventory {row['quantity']} seeds.",
        lot=dict(row),
    )


def record_storage(db, slots):
    lot_id = normalize_lot(slots.get("lot_id"))

    temperature = numeric(
        slots.get("temperature"), "Temperature"
    )

    humidity = numeric(
        slots.get("humidity"), "Humidity"
    )

    if not 0 <= humidity <= 100:
        raise BusinessError("Humidity must be between 0 and 100%.")

    within_limits = (
        MIN_TEMP <= temperature <= MAX_TEMP
        and humidity <= MAX_HUMIDITY
    )

    with db:
        db.execute("BEGIN IMMEDIATE")

        find_lot(db, lot_id)

        db.execute(
            """
            INSERT INTO storage_history
            (lot_id, temperature, humidity, notes)
            VALUES (?, ?, ?, ?)
            """,
            (
                lot_id,
                temperature,
                humidity,
                str(slots.get("notes") or ""),
            ),
        )

        if not within_limits:
            db.execute(
                """
                UPDATE seed_lots
                SET status = 'COMPROMISED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE lot_id = ?
                AND status = 'ACTIVE'
                """,
                (lot_id,),
            )

        current_status = find_lot(db, lot_id)["status"]

    if not within_limits:
        return success(
            f"SUCCESS: Storage reading saved for {lot_id}. "
            f"ALERT: Storage limits exceeded. "
            f"Current lot status: {current_status}.",
            within_limits=False,
        )

    return success(
        f"SUCCESS: Storage reading saved for {lot_id}. "
        "Reading is within demonstration storage limits.",
        within_limits=True,
    )


def storage_history(db, slots):
    lot_id = normalize_lot(slots.get("lot_id"))
    find_lot(db, lot_id)

    rows = db.execute(
        """
        SELECT * FROM storage_history
        WHERE lot_id = ?
        ORDER BY storage_id DESC
        """,
        (lot_id,),
    ).fetchall()

    if not rows:
        return success(
            f"SUCCESS: No storage readings found for {lot_id}."
        )

    readings = [
        f"{row['recorded_at']}: "
        f"{row['temperature']} C, "
        f"{row['humidity']}% humidity"
        for row in rows
    ]

    return success(
        f"SUCCESS: {len(rows)} storage reading(s) for {lot_id}.\n"
        + "\n".join(readings),
        readings=[dict(row) for row in rows],
    )


def update_status(db, slots):
    lot_id = normalize_lot(slots.get("lot_id"))

    status = required_text(
        slots.get("status"), "Status"
    ).upper()

    if status not in VALID_STATUSES:
        raise BusinessError("Invalid lot status.")

    with db:
        db.execute("BEGIN IMMEDIATE")

        lot = find_lot(db, lot_id)

        if lot["status"] == "SUPERSEDED" and status != "SUPERSEDED":
            raise BusinessError("A superseded lot cannot be reactivated.")

        if lot["status"] == "COMPROMISED" and status == "ACTIVE":
            raise BusinessError(
                "Compromised lots require authorized review "
                "before reactivation."
            )

        db.execute(
            """
            UPDATE seed_lots
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE lot_id = ?
            """,
            (status, lot_id),
        )

    return success(
        f"SUCCESS: Lot {lot_id} marked {status}."
    )


def start_trial(db, slots):
    lot_id = normalize_lot(slots.get("lot_id"))

    sample_size = positive_integer(
        slots.get("sample_size"), "Sample size"
    )

    with db:
        db.execute("BEGIN IMMEDIATE")

        lot = find_lot(db, lot_id)

        if lot["status"] != "ACTIVE":
            raise BusinessError(
                f"Trial blocked: lot {lot_id} is {lot['status']}."
            )

        excursion = db.execute(
            """
            SELECT 1 FROM storage_history
            WHERE lot_id = ?
            AND (
                temperature < ?
                OR temperature > ?
                OR humidity > ?
            )
            LIMIT 1
            """,
            (lot_id, MIN_TEMP, MAX_TEMP, MAX_HUMIDITY),
        ).fetchone()

        if excursion:
            raise BusinessError(
                "Trial blocked: recorded storage excursion."
            )

        if sample_size > lot["quantity"]:
            raise BusinessError(
                "Trial blocked: insufficient seed inventory."
            )

        cursor = db.execute(
            """
            UPDATE seed_lots
            SET quantity = quantity - ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE lot_id = ?
            AND status = 'ACTIVE'
            AND quantity >= ?
            """,
            (sample_size, lot_id, sample_size),
        )

        if cursor.rowcount != 1:
            raise BusinessError("Inventory reservation failed.")

        cursor = db.execute(
            """
            INSERT INTO viability_trials
            (lot_id, sample_size, status)
            VALUES (?, ?, 'INITIATED')
            """,
            (lot_id, sample_size),
        )

        trial_id = cursor.lastrowid

    return success(
        f"SUCCESS: Viability trial {trial_id} initiated "
        f"for {lot_id}. {sample_size} seeds reserved.",
        trial_id=trial_id,
    )


def check_eligibility(db, slots):
    lot_id = normalize_lot(slots.get("lot_id"))
    lot = find_lot(db, lot_id)
    if lot["status"] != "ACTIVE":
        raise BusinessError(f"Trial blocked: lot {lot_id} is {lot['status']}.")
    if db.execute("SELECT 1 FROM storage_history WHERE lot_id=? AND (temperature<? OR temperature>? OR humidity>?)", (lot_id, MIN_TEMP, MAX_TEMP, MAX_HUMIDITY)).fetchone():
        raise BusinessError("Trial blocked: recorded storage excursion.")
    sample = positive_integer(slots.get("sample_size", 1), "Sample size")
    if sample > lot["quantity"]:
        raise BusinessError("Trial blocked: insufficient seed inventory.")
    return success(f"Lot {lot_id} is eligible. No trial created; no seeds reserved.")


def list_trials(db, slots):
    lot_id = slots.get("lot_id")
    if lot_id:
        lot_id = normalize_lot(lot_id)
        find_lot(db, lot_id)
        rows = db.execute("SELECT * FROM viability_trials WHERE lot_id=? ORDER BY trial_id", (lot_id,)).fetchall()
    else:
        rows = db.execute("SELECT * FROM viability_trials ORDER BY trial_id").fetchall()
    lines = [f"Trial {r['trial_id']}: {r['lot_id']}, {r['sample_size']} seeds, {r['status']}" for r in rows]
    return success(f"Found {len(rows)} trial(s)." + ("\n" + "\n".join(lines) if lines else ""), trials=[dict(r) for r in rows])


def help_request(db, slots):
    return success("Commands: register lot (quantity in seeds), check lot, record storage reading, show storage history, mark lot status, check trial eligibility, start trial, list trials, cancel.")


OPERATIONS = {
    "check_eligibility": check_eligibility,
    "list_trials": list_trials,
    "help": help_request,
    "register": register,
    "get_lot": get_lot,
    "record_storage": record_storage,
    "storage_history": storage_history,
    "update_status": update_status,
    "start_trial": start_trial,
}


def execute(db, intent: Intent) -> Result:
    operation = OPERATIONS.get(intent.name)

    if operation is None:
        return failure("FAILED: Unsupported business operation.")

    try:
        return operation(db, intent.slots)

    except BusinessError as exc:
        return failure(f"FAILED: {exc}")

    except sqlite3.IntegrityError:
        return failure(
            "FAILED: Database constraint violation. "
            "Check duplicate IDs and input values."
        )

    except sqlite3.Error:
        return failure(
            "FAILED: Database operation could not be completed."
        )