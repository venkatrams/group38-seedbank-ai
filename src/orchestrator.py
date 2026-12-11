from .contracts import Intent, State
from .intent import parse
from .tools import execute


# 7.1 - Define mandatory parameters
REQUIRED_SLOTS = {
    "register": ("lot_id", "accession_id", "species", "quantity"),
    "get_lot": ("lot_id",),
    "record_storage": ("lot_id", "temperature", "humidity"),
    "storage_history": ("lot_id",),
    "update_status": ("lot_id", "status"),
    "start_trial": ("lot_id", "sample_size"),
    "check_eligibility": ("lot_id",),
    "list_trials": (),
    "help": (),
}


# 7.2 - Identify missing parameters
def missing_slots(intent: Intent) -> list[str]:
    required = REQUIRED_SLOTS.get(intent.name, ())
    return [
        slot for slot in required
        if intent.slots.get(slot) is None
        or intent.slots.get(slot) == ""
    ]


# 7.3 - Reuse conversation context
def apply_context(intent: Intent, state: State) -> Intent:
    slots = intent.slots.copy()

    if (
        intent.name != "register"
        and "lot_id" in REQUIRED_SLOTS.get(intent.name, ())
        and not slots.get("lot_id")
        and state.lot_id
    ):
        slots["lot_id"] = state.lot_id

    return Intent(intent.name, slots)

# 7.4 - Merge pending conversation parameters
def merge_pending(intent: Intent, state: State) -> Intent:
    if state.pending is None:
        return intent

    if intent.name == "unknown":
        slots = {**state.pending.slots, **intent.slots}
        return Intent(state.pending.name, slots)

    return intent


def respond(text: str, state: State, db) -> str:
    try:
        intent = parse(text, state)

        if intent.name == "cancel":
            state.pending = None
            return "Pending request cancelled. No database changes."
        if intent.name == "invalid_units":
            return "FAILED: Use individual seed counts, not weight units."

        # Handle unsupported input
        if intent.name == "unknown":
            if state.pending is None:
                return "Sorry, I could not understand your request."

            missing = missing_slots(state.pending)

            if not any(
                intent.slots.get(slot) not in (None, "")
                for slot in missing
            ):
                return "Please provide: " + ", ".join(missing)

        # A different explicit request overrides pending work
        if (
            state.pending is not None
            and intent.name not in ("unknown", state.pending.name)
        ):
            state.pending = None

        # Resolve pending information and context
        intent = merge_pending(intent, state)
        intent = apply_context(intent, state)

        # Validate supported intent
        if intent.name not in REQUIRED_SLOTS:
            return "This operation is not supported."

        # Check mandatory parameters
        missing = missing_slots(intent)

        if missing:
            state.pending = intent
            return "Please provide: " + ", ".join(missing)

        # Execute the business operation
        state.pending = None
        result = execute(db, intent)

        # Update context only after successful execution
        if result.status == "success":
            if intent.slots.get("lot_id"):
                state.lot_id = intent.slots["lot_id"]

        return result.message

    except Exception:
        return "Unable to process the request. Please try again."