from .contracts import Intent, State

def parse(text: str, state: State) -> Intent:
    # TODO Sai: extract intent and slots, including follow-up answers.
    return Intent('unknown')
