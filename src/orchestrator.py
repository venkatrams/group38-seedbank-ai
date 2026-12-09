from .contracts import State
from .intent import parse
from .tools import execute

def respond(text: str, state: State, db) -> str:
    # TODO Venkat: merge pending slots, clarify, dispatch, update state only as appropriate.
    return execute(db, parse(text, state)).message
