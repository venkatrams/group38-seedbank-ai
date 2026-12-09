# Group 38 – Botanical Seed-Bank Coordinator (Phase I)

## What it does
Tracks seed-lot accession identity, storage-condition history and viability trials.
A storage excursion marks an ACTIVE lot as COMPROMISED. Trials are blocked for
SUPERSEDED or COMPROMISED lots. The assistant supports lot checks, storage-history
queries, trial eligibility checks, clarification and multi-turn lot context.

This is a deterministic intent/dialogue-management prototype, not an LLM or RAG
system. That is a deliberate Phase I baseline; document this limitation.

## Run on a laptop (Streamlit)
1. Python 3.10+.
2. `python -m venv .venv`
3. Activate the environment.
4. `pip install -r requirements.txt`
5. `streamlit run src/app.py`

## Run the business logic in Carnets / Jupyter
The core logic uses only Python standard-library modules. Open
`Carnets_SeedBank_Demo.ipynb` and run cells from top to bottom. If you copy
`src/app.py` into a notebook, omit the final `main()` call; use `run_cli()` or
call the functions directly. Streamlit itself does not run inside Carnets.

## Tests
From the project root:
`python -m unittest discover -s tests -v`

Ten tests are included: five primary scenarios, negative/edge inputs, graceful
recovery, clarification and a multi-turn context test. Run them and record the
actual output; do not claim tests passed unless you run them.

## Database
SQLite file `seedbank.db` is created automatically in the project root.
Use synthetic/demo records only. Do not commit confidential data.

## Architecture
User message / form -> input validation -> deterministic intent handler or
business function -> SQLite transaction -> truthful response -> UI.
`src/app.py` contains persistence, business rules, dialogue state and Streamlit UI.

## Known limitations
- No protocol-document retrieval / RAG, LLM, authentication or role-based approvals.
- No accession amendment/version workflow; lot status is currently a simple controlled field.
- No automatic scientific viability prediction; trial results are manually entered.
- The assistant is rule-based and supports a limited set of phrasings.
- This is a classroom prototype, not a production seed-bank system.

## Four-member contribution evidence
Fill `CONTRIBUTIONS.md` with real names/registration details, owned modules,
file/function names, commit IDs, challenges and resolutions. Each member must
make and explain genuine commits and run their own component in the Stream video.

## AI assistance disclosure
Disclose any AI tools, prompts and generated/adapted code according to course rules.
Every member must understand and be able to defend the submitted implementation.
