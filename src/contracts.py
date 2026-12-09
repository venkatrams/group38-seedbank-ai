from dataclasses import dataclass, field
from typing import Any

@dataclass
class Intent:
    name: str
    slots: dict[str, Any] = field(default_factory=dict)

@dataclass
class State:
    lot_id: str | None = None
    pending: Intent | None = None

@dataclass
class Result:
    status: str  # success, failed, simulated, pending_approval
    message: str
    data: dict[str, Any] = field(default_factory=dict)
