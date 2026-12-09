from src.database import connect, initialize
from src.memory import new_state
from src.orchestrator import respond

def main():
    db = connect(); initialize(db); state = new_state()
    print('Seed-bank scaffold. Type exit to quit.')
    try:
        while True:
            text = input('You: ')
            if text.lower().strip() == 'exit': break
            print('Assistant:', respond(text, state, db))
    finally: db.close()
if __name__ == '__main__': main()
