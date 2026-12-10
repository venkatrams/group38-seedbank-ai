"""Session memory, context tracking, and safe turn execution utilities."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Callable
from uuid import uuid4

from .contracts import Intent, State

VALID_ROLES = frozenset({"user", "assistant"})
EMPTY_INPUT_PROMPT = (
    "Please enter a seed-bank request (for example: 'get lot SL001' or 'help')."
)

ResponderFn = Callable[[str, State, Any], str]


def _generate_session_id() -> str:
    """Return a short unique identifier for isolating chat sessions."""
    return uuid4().hex[:12]


def new_state() -> State:
    """Return a fresh, isolated conversation state."""
    return State()


def reset_state(state: State) -> State:
    """Clear active lot context and pending intent on an existing State."""
    state.lot_id = None
    state.pending = None
    return state


def remember_lot(state: State, lot_id: str | None) -> State:
    """Store or clear the active lot identifier in conversation state."""
    if lot_id is None:
        state.lot_id = None
    else:
        cleaned = str(lot_id).strip()
        state.lot_id = cleaned or None
    return state


def set_pending(state: State, intent: Intent | None) -> State:
    """Set or clear the pending multi-turn intent on conversation state."""
    if intent is not None and not isinstance(intent, Intent):
        raise TypeError("pending intent must be an Intent instance or None")
    state.pending = intent
    return state


def clear_pending(state: State) -> State:
    """Clear any pending multi-turn intent on conversation state."""
    state.pending = None
    return state


def context_summary(state: State) -> dict[str, Any]:
    """Return a safe, read-only summary of active lot and pending slots."""
    if state.pending is None:
        pending_intent = None
        pending_slots: dict[str, Any] = {}
    else:
        pending_intent = state.pending.name
        pending_slots = dict(state.pending.slots)

    return {
        "lot_id": state.lot_id,
        "pending_intent": pending_intent,
        "pending_slots": pending_slots,
    }


def append_message(
    history: list[dict[str, str]],
    role: str,
    content: str,
    max_messages: int | None = None,
) -> list[dict[str, str]]:
    """Validate role, ignore blank content, and append a chat message."""
    if role not in VALID_ROLES:
        raise ValueError(f"Invalid role {role!r}; expected 'user' or 'assistant'.")

    if content is None:
        return history

    cleaned = str(content).strip()
    if not cleaned:
        return history

    history.append({"role": role, "content": cleaned})

    if max_messages is not None:
        if max_messages <= 0:
            history.clear()
        elif len(history) > max_messages:
            del history[:-max_messages]

    return history


def count_user_turns(history: Sequence[dict[str, str]]) -> int:
    """Return the number of user turns recorded in a chat history."""
    return sum(1 for msg in history if msg.get("role") == "user")


@dataclass
class SessionMemory:
    """Isolated session container holding conversation state and chat history."""

    state: State = field(default_factory=new_state)
    history: list[dict[str, str]] = field(default_factory=list)
    session_id: str = field(default_factory=_generate_session_id)

    def reset(self) -> SessionMemory:
        """Reset conversation state and clear chat history for this session."""
        return reset_session(self)

    def add_message(
        self,
        role: str,
        content: str,
        max_messages: int | None = None,
    ) -> list[dict[str, str]]:
        """Append a validated message to this session's history."""
        return append_message(self.history, role, content, max_messages=max_messages)

    def summary(self) -> dict[str, Any]:
        """Return active context summary including session metadata."""
        info = context_summary(self.state)
        info["session_id"] = self.session_id
        info["turn_count"] = self.turn_count()
        return info

    def turn_count(self) -> int:
        """Return the number of user turns recorded in this session."""
        return count_user_turns(self.history)


def new_session(session_id: str | None = None) -> SessionMemory:
    """Create a fresh, isolated SessionMemory instance."""
    cleaned_id = str(session_id).strip() if session_id is not None else ""
    resolved_id = cleaned_id or _generate_session_id()
    return SessionMemory(state=new_state(), history=[], session_id=resolved_id)


def reset_session(session: SessionMemory) -> SessionMemory:
    """Reset state and clear history on an existing SessionMemory."""
    reset_state(session.state)
    session.history.clear()
    return session


def run_turn(
    text: str,
    state: State,
    db,
    history: list[dict[str, str]] | None = None,
    responder: ResponderFn | None = None,
) -> str:
    """Validate user input, invoke the responder safely, and update history."""
    if text is None or not isinstance(text, str):
        return EMPTY_INPUT_PROMPT

    cleaned = text.strip()
    if not cleaned:
        return EMPTY_INPUT_PROMPT

    if responder is None:
        from .orchestrator import respond as default_respond

        active_responder: ResponderFn = default_respond
    else:
        active_responder = responder

    try:
        raw_reply = active_responder(cleaned, state, db)
        reply = str(raw_reply).strip() if raw_reply is not None else ""
        if not reply:
            reply = "Request failed: assistant returned an empty response."
    except Exception as exc:
        reply = (
            f"Request failed ({exc.__class__.__name__}): unable to process your "
            "request safely. No changes were confirmed."
        )

    if history is not None:
        append_message(history, "user", cleaned)
        append_message(history, "assistant", reply)

    return reply
