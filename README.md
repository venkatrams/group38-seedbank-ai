# SeedKeeper — Group 38 Phase I
Botanical seed-bank accession and viability-trial coordinator. Synthetic data only.
See [architecture](docs/architecture.md) and [evaluation](docs/evaluation.md).
## Setup (Windows)
```cmd
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```
CLI: `python cli.py`. Tests: `python -m unittest discover -s tests -v`.
Python 3.12.10 and Streamlit 1.68.0 were reported for local development; requirements allow Streamlit >=1.30,<2. Record actual versions in lab. No API keys or GPU required. SQLite initializes automatically. Use a fresh working directory/database for reproducible demonstrations; do not delete existing records without backup.
Example: `Register lot LOT-103, species: Barley, accession: ACC-103, quantity: 500 seeds` then `Check lot LOT-103`. Expected: registration success and ACTIVE inventory 500 on a fresh database. `Start trial for LOT-103` asks for sample_size; `100` reserves seeds and creates a trial. See evidence/ for local results.
Limitations: pattern-based NLP, illustrative thresholds, no authentication, no automatic cancellation of existing trials, no LLM/RAG. See CONTRIBUTIONS.md for verified ownership (team must complete). Prayogshala and Stream evidence pending.

## Team ownership
- Venkatram Sunkara: Scaffold; orchestration (respond, apply_context, merge_pending); backend adaptation (execute, start_trial); shared integration, safety, branding and evidence. (af03cca, 4581180, 2ca910a, 76d463d, dbe94fb, dfdc55f, 3d57bfa, d572b1d).
- Shivanjali: Original reference backend: register_lot, record_storage, trial_block_reason, create_trial; reference tests. (2ca910a (import by Venkat; original author commit pending)).
- Raghavendra: app.py, cli.py, src/memory.py, tests/test_memory.py; render_app, submit_prompt, SessionMemory, run_turn. (48b79a6).
- NEDUNURI SATYA SAI PRABHAKARA KAMESWAR: src/intent.py, tests/test_intent (later renamed .py); parse, _entities, _classify. (ea4699d, 0a8e978).
See CONTRIBUTIONS.md for pending member verification.

## Shared team integration

Phase I integration was a collaborative Group 38 effort, combining all four members’ technical modules. Shared integration, troubleshooting and validation are credited to the team; Git commit authorship remains individually attributed.


## Group 38 - Team Registration Details

| Member | BITS Registration ID |
|---|---|
| Venkatram Sunkara | 2025AA05546 |
| Shivanjali | 2025AA05536 |
| Raghavendra | 2025AA05984 |
| Nedunuri Satya Sai Prabhakara Kameswar | 2025AA05450 |

System integration, troubleshooting and validation are collective team contributions.
