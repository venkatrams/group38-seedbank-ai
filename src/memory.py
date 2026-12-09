from .contracts import State

def new_state() -> State:
    return State()
# TODO Raghav: session isolation, reset and context handling with orchestrator.
