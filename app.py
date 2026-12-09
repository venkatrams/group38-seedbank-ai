import streamlit as st
from src.database import connect, initialize
from src.memory import new_state
from src.orchestrator import respond
st.title('Group 38 Seed-bank — scaffold')
if 'state' not in st.session_state: st.session_state.state = new_state()
if 'messages' not in st.session_state: st.session_state.messages = []
for role, msg in st.session_state.messages:
    with st.chat_message(role): st.write(msg)
if text := st.chat_input('Enter a request'):
    db = connect()
    try:
        initialize(db); answer = respond(text, st.session_state.state, db)
    finally: db.close()
    st.session_state.messages.extend([('user',text),('assistant',answer)])
    st.rerun()
