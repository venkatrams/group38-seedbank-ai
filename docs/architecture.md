# SeedKeeper — architecture
Baseline: d572b1da6ba66ca79ce4857021cf6ed75219779e.
Python, Streamlit/CLI and SQLite; deterministic NLP, no external model. `app.submit_prompt` opens and initializes the database, calls `memory.run_turn`, then closes the connection. `orchestrator.respond(text, state, db)` invokes `intent.parse`, resolves pending slots and active lot, and invokes `tools.execute(db, intent)`. Contracts are Intent(name, slots), State(lot_id, pending), Result(status, message, data). Session state is separate from durable records. Database foreign keys are enabled. Trial reservation and creation are atomic; historical excursions and non-active lots block new trials. Demonstration thresholds: 2–5 °C, humidity <=30%; not scientific guidance. Existing trials are not cancelled automatically. No authentication or approval workflow. Rule-based language coverage is limited.

## System Architecture
![01_System_Architecture](diagrams/01_System_Architecture.png)

## Component Architecture
![02_Component_Architecture](diagrams/02_Component_Architecture.png)

## Conversation Workflow
![03_Conversation_Workflow](diagrams/03_Conversation_Workflow.png)

## Database ERD
![04_Database_ERD](diagrams/04_Database_ERD.png)

## Lot Status Transitions
![05_Lot_Status_Transitions](diagrams/05_Lot_Status_Transitions.png)
