# Contribution record — Git evidence through 10 December 2026

| Member | Technical contribution | Commit evidence | Video / signature verification |
|---|---|---|---|
| Venkatram Sunkara | Scaffold; orchestration (respond, apply_context, merge_pending); backend adaptation (execute, start_trial); shared integration, safety, branding and evidence. | af03cca, 4581180, 2ca910a, 76d463d, dbe94fb, dfdc55f, 3d57bfa, d572b1d | Pending |
| Shivanjali | Original reference backend: register_lot, record_storage, trial_block_reason, create_trial; reference tests. | 2ca910a (import by Venkat; original author commit pending) | Pending |
| Raghavendra V | app.py, cli.py, src/memory.py, tests/test_memory.py; render_app, submit_prompt, SessionMemory, run_turn. | 48b79a6, aa4b768 | Demo recorded (STREAM_LINK.txt); Raghavendra V / 2026-12-11 |
| NEDUNURI SATYA SAI PRABHAKARA KAMESWAR | src/intent.py, tests/test_intent (later renamed .py); parse, _entities, _classify. | ea4699d, 0a8e978 | Pending |

Original backend import 2ca910a was authored by Venkat; Shivanjali’s original commit is not present in supplied history (`72e84f0` merges `Carnets_SeedBank_Demo.ipynb` under `2025aa05536-art`). Venkat-authored commits record SQLite cleanup, test discovery, backend adaptation, safety controls and evidence capture within the shared team integration effort. Sai committed Prayogshala lab screenshots (`9781cd4`) and the SharePoint link in `STREAM_LINK.txt` (`44a8c67`). Local integrated tests: 62/62.

**Confirmed technical challenges (Raghavendra V, 2025AA05984):** (1) Prevented potential circular imports between `src/memory.py` and `src/orchestrator.py` by lazy-importing `respond` inside `run_turn()`; (2) enforced isolated per-tab Streamlit session state via `SessionMemory`/`init_session_state` and guaranteed Windows SQLite connection cleanup inside `finally` blocks across `app.py` and `cli.py`. Sai and Shivanjali must confirm personal challenges/resolutions and sign; video timestamps to be finalized with Stream verification.

## Shared team integration

Phase I integration was a collaborative Group 38 effort, combining all four members’ technical modules. Shared integration, troubleshooting and validation are credited to the team; Git commit authorship remains individually attributed.


## Group 38 - Team Registration Details

| Member | BITS Registration ID |
|---|---|
| Venkatram Sunkara | 2025AA05546 |
| Shivanjali | 2025AA05536 |
| Raghavendra V | 2025AA05984 |
| Nedunuri Satya Sai Prabhakara Kameswar | 2025AA05450 |

System integration, troubleshooting and validation are collective team contributions.
