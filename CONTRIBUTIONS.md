# Contribution Record — Group 38
Git evidence through 11 December 2026

## Individual Technical Contributions

| Member | Technical contribution | Commit evidence | Video / signature verification |
|---|---|---|---|
| Venkatram Sunkara | Project scaffolding, system architecture, orchestration (respond, apply_context, merge_pending), database integration, backend adaptation (execute, start_trial), transactional safeguards, automated testing, shared integration, branding and technical documentation. | af03cca, 4581180, 2ca910a, 76d463d, dbe94fb, dfdc55f, 3d57bfa, d572b1d | 00:00–03:42; 16:01–17:26. VenkatRam S / 2026-12-11 |
| Shivanjali | Original reference backend: register_lot, record_storage, trial_block_reason, create_trial and reference tests. | 2ca910a (import by Venkat), 72e84f0 (reference notebook merge); e96890e (reported in contribution report, provenance to be verified) | 11:57–16:01. Shivanjali T / 2026-12-11 |
| Raghavendra V | app.py, cli.py, src/memory.py, tests/test_memory.py; render_app, submit_prompt, SessionMemory, run_turn. | 48b79a6, aa4b768 | 07:46–11:57. Raghavendra V / 2026-12-11 |
| Nedunuri Satya Sai Prabhakara Kameswar | Intent classification, entity and slot extraction, src/intent.py, tests/test_intent.py; parse, _entities, _classify; Prayogshala execution evidence and video link documentation. | ea4699d, 0a8e978, 9781cd4, 44a8c67 | 03:42–07:46. N S S P Kameswar / 2026-12-11 |

## Technical Challenges and Resolutions

### Venkatram Sunkara

- Resolved Windows SQLite connection cleanup issues.
- Corrected automated test discovery and integration issues.
- Implemented transactional inventory safeguards and backend validation.
- Integrated conversational orchestration, context handling and safety controls.
- Coordinated regression testing, system integration and evidence collection.

### Shivanjali

- Developed the original reference backend for seed-lot registration, storage history and viability-trial eligibility.
- Implemented reference business rules and supporting tests.
- Technical Challenge : Enforcing seed-lot eligibility and inventory constraints while maintaining consistent storage and viability-trial records.
  Resolution : Implemented backend validation through register_lot, register_storage, trial_reason and plan_trial to maintain data integrity and prevent invalid viability-trial creation.

### Raghavendra V

- Prevented potential circular imports between src/memory.py and src/orchestrator.py by lazy-importing respond inside run_turn().
- Enforced isolated per-tab Streamlit session state using SessionMemory and init_session_state.
- Ensured Windows SQLite connection cleanup using finally blocks across app.py and cli.py.

### Sai Kameswar

- Addressed the challenge of distinguishing incomplete standalone requests from context-dependent responses, such as numeric sample sizes.
- Implemented structured intent classification and entity extraction integrated with pending-intent handling and conversational state.
- Contributed Prayogshala execution screenshots and video link documentation.

## Repository Evidence and Authorship

The original backend import (2ca910a) was authored by Venkatram. Commit 72e84f0 merges Carnets_SeedBank_Demo.ipynb under 2025aa05536-art. Original backend authorship is distinguished from subsequent integration and adaptation.

Venkatram-authored commits document SQLite cleanup, test discovery, backend adaptation, transactional safeguards, conversational safety controls and evidence collection.

Sai contributed Prayogshala screenshots (9781cd4) and the SharePoint video link in STREAM_LINK.txt (44a8c67).

## Shared Team Integration

Phase I integration was a collaborative Group 38 effort, combining all four members' technical modules.

Shared integration, troubleshooting and validation are credited to the team, while Git commit authorship remains individually attributed.

## Validation Results

- Local automated tests: 62/62 passed.
- Primary functional scenarios: 5/5 passed.
- Negative and edge scenarios: 2/2 passed.
- Prayogshala execution screenshots and automated testing evidence included in the technical report.

## Video Demonstration

Total recorded duration: 17 minutes and 26 seconds.

The video reference is available in STREAM_LINK.txt.

## Group 38 — Team Registration Details

| Member | BITS Registration ID |
|---|---|
| Venkatram Sunkara | 2025AA05546 |
| Shivanjali | 2025AA05536 |
| Raghavendra V | 2025AA05984 |
| Nedunuri Satya Sai Prabhakara Kameswar | 2025AA05450 |

## Individual Contribution Declaration

We declare that the identified contributions are accurate, code and evaluation evidence are authentic, AI assistance is disclosed, and every member can explain and reproduce their own work.

System integration, troubleshooting and validation are collective team contributions.

| Member | Signature / Date |
|---|---|
| Venkatram Sunkara | Venkatram S / 2026-12-11 |
| Shivanjali | Shivanjali T / 2026-12-11 |
| Raghavendra V | Raghavendra V / 2026-12-11 |
| Nedunuri Satya Sai Prabhakara Kameswar | N S S P Kameswar / 2026-12-11 |
