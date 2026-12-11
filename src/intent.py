import re
from typing import Any

from .contracts import Intent, State


# Lot and accession identifiers used by the CLI, Streamlit UI, and database.
_LOT = re.compile(
    r"\b(?:LOT[-_][A-Z0-9][A-Z0-9_-]*|SL\d+[A-Z0-9_-]*)\b",
    re.IGNORECASE,
)
_ACCESSION = re.compile(r"\bACC[-_][A-Z0-9][A-Z0-9_-]*\b", re.IGNORECASE)
_NUMBER = r"-?\d+(?:\.\d+)?"

_LOT_WORDS = frozenset(
    {
        "check",
        "details",
        "history",
        "it",
        "lot",
        "record",
        "status",
        "storage",
        "trial",
    }
)

_REQUIRED_SLOTS = {
    "register": ("lot_id", "accession_id", "species", "quantity"),
    "get_lot": ("lot_id",),
    "record_storage": ("lot_id", "temperature", "humidity"),
    "storage_history": ("lot_id",),
    "update_status": ("lot_id", "status"),
    "start_trial": ("lot_id", "sample_size"),
    "check_eligibility": ("lot_id",),
}


def _number(value: str) -> int | float:
    parsed = float(value)
    return int(parsed) if parsed.is_integer() else parsed


def _match_number(pattern: str, text: str) -> int | float | None:
    match = re.search(pattern, text, re.IGNORECASE)
    return _number(match.group(1)) if match else None


def _entities(text: str) -> dict[str, Any]:
    slots: dict[str, Any] = {}
    lot = _LOT.search(text)
    if lot:
        slots["lot_id"] = lot.group(0).rstrip("-_").upper()
    else:
        labeled_lot = re.search(
            r"\blot(?:[_\s]*(?:id|no\.?|number))?\s*(?:is|:|=|#)?\s*"
            r"([A-Z0-9][A-Z0-9_-]*)",
            text,
            re.IGNORECASE,
        )
        if labeled_lot:
            candidate = labeled_lot.group(1).rstrip("-_").upper()
            if candidate and candidate.lower() not in _LOT_WORDS:
                slots["lot_id"] = candidate

    accession = re.search(
        r"\baccession(?:[_\s]*(?:id|no\.?|number))?\s*(?:is|:|=|#)?\s*"
        r"([A-Z0-9][A-Z0-9_-]*)",
        text,
        re.IGNORECASE,
    )
    if accession:
        slots["accession_id"] = accession.group(1).rstrip("-_").upper()
    else:
        accession = _ACCESSION.search(text)
        if accession:
            slots["accession_id"] = accession.group(0).upper()

    species = re.search(
        r"\bspecies\s*(?:is|:|=)?\s*([A-Za-z][A-Za-z0-9 _.-]*?)"
        r"(?=\s*(?:[,;.]|\baccession\b|\bquantity\b|\b(?:received|storage)\b)|$)",
        text,
        re.IGNORECASE,
    )
    if species:
        slots["species"] = species.group(1).strip()

    quantity = _match_number(
        rf"\b(?:quantity|amount)\s*(?:is|:|=)?\s*({_NUMBER})", text
    )
    if quantity is None:
        quantity = _match_number(rf"\b({_NUMBER})\s*(?:g|grams?)\b", text)
    if quantity is not None:
        slots["quantity"] = quantity

    temperature = _match_number(
        rf"\btemperature\s*(?:is|of|:|=)?\s*({_NUMBER})", text
    )
    if temperature is None:
        temperature = _match_number(
            rf"({_NUMBER})\s*(?:°\s*)?(?:celsius|degrees?\s*c|deg\s*c|°c|c)\b",
            text,
        )
    if temperature is not None:
        slots["temperature"] = temperature

    humidity = _match_number(
        rf"\bhumidity\s*(?:is|of|:|=)?\s*({_NUMBER})\s*(?:%|percent)?", text
    )
    if humidity is None:
        humidity = _match_number(rf"({_NUMBER})\s*(?:%|percent)\b", text)
    if humidity is not None:
        slots["humidity"] = humidity

    status = re.search(r"\b(ACTIVE|SUPERSEDED|COMPROMISED)\b", text, re.IGNORECASE)
    if status:
        slots["status"] = status.group(1).upper()

    sample_size = _match_number(
        rf"\b(?:sample\s*size|sample|seeds?)\s*(?:is|:|=|of)?\s*({_NUMBER})",
        text,
    )
    if sample_size is None:
        sample_size = _match_number(rf"\b({_NUMBER})\s+seeds?\b", text)
    if sample_size is not None:
        slots["sample_size"] = sample_size

    notes = re.search(r"\bnotes?\s*(?:is|:|=)\s*(.+)", text, re.IGNORECASE)
    if notes:
        slots["notes"] = notes.group(1).strip().rstrip(".")

    return slots


def _classify(text: str, lower: str) -> str:
    if lower in {"help", "options", "what can you do"}:
        return "help"
    if re.search(r"\b(?:list|show|all)\s+(?:the\s+)?trials?\b", lower):
        return "list_trials"
    if not re.match(r"^(?:please\s+)?(?:record|log|add|save|enter)\b", lower) and any(term in lower for term in ("storage history", "storage log", "readings")):
        return "storage_history"
    if not re.match(r"^(?:please\s+)?(?:record|log|add|save|enter)\b", lower) and re.search(r"\b(?:history|logs?)\b", lower) and "storage" in lower:
        return "storage_history"
    if re.search(
        r"\b(?:record|log|add|save|enter)\b.{0,30}\b"
        r"(?:storage|reading|temperature|humidity)\b",
        lower,
    ) or (
        re.search(r"\b(?:temperature|humidity)\b", lower)
        and re.search(r"\b(?:record|log|reading|storage)\b", lower)
    ):
        return "record_storage"
    if re.match(r"^(?:is|was|what|check|show|tell|does)\b", lower) and re.search(r"\b(?:active|compromised|superseded|status)\b", lower):
        return "get_lot"
    if re.search(
        r"\b(?:update|change|set|mark)\b.{0,30}"
        r"\b(?:status|active|superseded|compromised)\b",
        lower,
    ) or re.search(
        r"^(?:please\s+)?(?:supersede|compromise|activate)\b", lower
    ):
        return "update_status"
    if re.search(
        r"\b(?:register|registering|add(?:ed)?|new)\b.{0,20}\b(?:lot|seed\s*lot)\b",
        lower,
    ) or "register lot" in lower:
        return "register"
    if re.search(r"\b(?:trial|viability)\b", lower) and re.search(r"\b(?:eligible|eligibility|can i|check|could i|should i)\b", lower):
        return "check_eligibility"
    if re.search(r"\b(?:trial|viability)\b", lower) and re.search(
        r"\b(?:plan|create|start|eligible|eligibility|schedule|can i|check)\b",
        lower,
    ):
        return "start_trial"
    if re.search(r"\b(?:check|status|details|describe)\b", lower) or (
        (_LOT.search(text) or re.search(r"\blot\b", lower))
        and re.search(r"\b(?:show|get|find|tell(?: me)?(?: about)?|lot)\b", lower)
    ):
        return "get_lot"
    return "unknown"


def _pending_answer(
    text: str,
    pending: Intent | None,
    entities: dict[str, Any],
) -> None:
    if pending is None:
        return

    required = _REQUIRED_SLOTS.get(pending.name, ())
    missing = [
        slot
        for slot in required
        if pending.slots.get(slot) is None or pending.slots.get(slot) == ""
    ]
    if len(missing) != 1:
        return

    slot = missing[0]
    if slot in entities:
        return

    answer = text.strip().rstrip(".")
    if slot in {"quantity", "temperature", "humidity", "sample_size"}:
        number = re.fullmatch(
            rf"\s*({_NUMBER})(?:\s*(?:g|grams?|°?\s*c(?:elsius)?|%|percent|seeds?))?\s*",
            answer,
            re.IGNORECASE,
        )
        if number:
            entities[slot] = _number(number.group(1))
    elif slot == "species" and re.fullmatch(
        r"[A-Z][a-z]+ [a-z][a-z-]+", answer
    ):
        entities[slot] = answer


def parse(text: str, state: State) -> Intent:
    """Classify a supported request and extract its explicitly stated slots."""
    message = str(text or "").strip()
    if not message:
        return Intent("unknown")

    lower = message.lower()
    if lower.rstrip(".!?") in {"cancel", "cancel request", "never mind", "nevermind"}:
        return Intent("cancel")
    if re.search(r"\b(?:do not|don't|never|not)\b", lower):
        return Intent("unknown")
    if re.search(r"\d\s*(?:g|grams?|kg|kilograms?|mg|milligrams?|lbs?|pounds?|oz|ounces?)\b", lower):
        return Intent("invalid_units")
    entities = _entities(message)

    if re.match(r"^(?:please\s+)?(?:don't|do not|never|cancel)\b", lower):
        return Intent("unknown")
    if re.search(r"\b(?:trial\s+report|make\s+it|bloom)\b", lower):
        return Intent("unknown")

    name = _classify(message, lower)
    pending = state.pending
    has_action_word = re.search(
        r"\b(?:make|show|check|record|log|update|change|set|mark|register|add|"
        r"create|plan|start|schedule|list|tell|find|do|can|what|why|how)\b",
        lower,
    )
    writes = {"register": "register|add", "record_storage": "record|log|add|save|enter", "update_status": "update|change|set|mark|supersede|compromise|activate", "start_trial": "plan|create|start|schedule"}
    if name in writes and (not re.match(r"^(?:please\s+)?(?:" + writes[name] + r")\b", lower) or "?" in message):
        return Intent("unknown")
    if name == "unknown" and not has_action_word:
        _pending_answer(message, pending, entities)
    followup = False
    if name == "unknown" and pending and entities and not has_action_word:
        missing = {k for k in _REQUIRED_SLOTS.get(pending.name, ()) if pending.slots.get(k) in (None, "")}
        entities = {k: v for k, v in entities.items() if k in missing}
        if entities:
            name = pending.name
            followup = True
    if name == "unknown":
        return Intent("unknown")

    slots: dict[str, Any] = {}
    if followup and pending and pending.name == name:
        slots.update(pending.slots)
    slots.update(entities)

    if name in {
        "get_lot",
        "storage_history",
        "record_storage",
        "update_status",
        "start_trial",
        "list_trials",
        "check_eligibility",
    }:
        if "lot_id" not in slots and state.lot_id:
            slots["lot_id"] = state.lot_id.upper()

    if name == "register":
        if "quantity" not in slots and "sample_size" in slots:
            slots["quantity"] = slots["sample_size"]
        slots.pop("sample_size", None)
    return Intent(name, slots)
