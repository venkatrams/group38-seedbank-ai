# SeedKeeper — Group 38 Phase I

Botanical seed-bank accession and viability-trial coordinator.

BITS Pilani WILP | M.Tech AI & ML  
AIMLCZG521 — Conversational AI  
Assignment 1 — Phase I | December 2026

## Project Overview

SeedKeeper is a context-aware conversational application for managing seed-bank operations using synthetic data.

The application supports:

- Seed-lot registration and retrieval.
- Storage history recording and excursion detection.
- Multi-turn conversations and contextual clarification.
- Viability-trial initiation and inventory reservation.
- Prevention of trials on compromised or superseded lots.
- Transactional SQLite operations and database persistence.
- Streamlit and command-line interfaces.

## Architecture and Documentation

- [System Architecture](docs/architecture.md)
- [Evaluation and Testing](docs/evaluation.md)
- [Individual Contributions](CONTRIBUTIONS.md)
- [AI Assistance Disclosure](AI_ASSISTANCE.md)
- [Video Demonstration](STREAM_LINK.txt)
- [Execution Evidence](evidence/)

## Setup (Windows)

```cmd
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

### Command-Line Interface

```cmd
python cli.py
```

### Automated Tests

```cmd
python -m unittest discover -s tests -v
```

## Runtime Environment

- Python 3.12.10 (reported local development version).
- Streamlit 1.68.0 (reported local development version).
- Streamlit dependency: >=1.30,<2.
- SQLite database with automatic initialization.
- CPU-only execution.
- No external API keys or GPU required.

Use a fresh working directory or database for reproducible demonstrations. Back up existing database records before performing any reset.

## Example Conversational Workflow

1. Register lot LOT-103, species: Barley, accession: ACC-103, quantity: 500 seeds
2. Check lot LOT-103
3. Verify ACTIVE status and inventory of 500 seeds.
4. Start trial for LOT-103
5. Enter 100 when prompted for the sample size.
6. Verify successful trial initiation and remaining inventory of 400 seeds.

## Evaluation Results

| Test category | Local tests passed |
|---|---:|
| Backend | 15 |
| Intent recognition | 12 |
| UI / Memory / CLI | 13 |
| NLP safety | 11 |
| Orchestrator | 9 |
| Scaffold | 2 |
| Total | 62/62 |

| Functional evaluation | Result |
|---|---:|
| Primary scenarios | 5/5 |
| Negative scenarios | 2/2 |
| Total scenarios | 7/7 |

Results apply to the defined test cases and demonstration scenarios, not all possible conversational inputs.

## Prayogshala Execution

The application was executed in the BITS Pilani Prayogshala laboratory environment.

Execution evidence includes:

- Application startup.
- Seed-lot registration and retrieval.
- Duplicate registration rejection.
- Multi-turn trial initiation.
- Storage excursion detection.
- Compromised-lot trial prevention.
- Database persistence and inventory verification.
- Automated test execution.

Prayogshala screenshots corroborate selected functional scenarios and complement the local integrated evaluation.

Exact laboratory runtime versions and hardware specifications were not recorded in the available execution evidence.

## Group Video Demonstration

Total recorded duration: 17 minutes and 26 seconds.

The video link is available in [STREAM_LINK.txt](STREAM_LINK.txt).

| Member | Video timestamp |
|---|---|
| Venkatram Sunkara | 00:00–03:42; 16:01–17:26 |
| Sai Kameswar | 03:42–07:46 |
| Raghavendra V | 07:46–11:57 |
| Shivanjali | 11:57–16:01 |

## Team Ownership

### Venkatram Sunkara — Group Coordinator

System architecture, project scaffolding, conversational orchestration, context management, database integration, backend adaptation, transactional safeguards, automated testing, safety controls, branding and technical documentation.

### Shivanjali

Original reference backend implementation covering seed-lot registration, storage history, trial eligibility, business rules and reference tests.

### Raghavendra V

Streamlit application, command-line interface, session memory, conversational state isolation and UI/memory testing.

### Sai Kameswar

Intent classification, entity and slot extraction, intent testing, Prayogshala execution evidence and video link documentation.

Detailed technical contributions, commit evidence and individual declarations are maintained in [CONTRIBUTIONS.md](CONTRIBUTIONS.md).

## Shared Team Integration

Phase I integration was a collaborative Group 38 effort, combining all four members' technical modules.

Shared integration, troubleshooting and validation are credited to the team, while Git commit authorship remains individually attributed.

## Group 38 — Team Registration Details

| Member | BITS Registration ID |
|---|---|
| Venkatram Sunkara | 2025AA05546 |
| Shivanjali | 2025AA05536 |
| Raghavendra V | 2025AA05984 |
| Nedunuri Satya Sai Prabhakara Kameswar | 2025AA05450 |

## Current Limitations

- Pattern-based NLP with limited linguistic coverage.
- Illustrative, non-species-specific storage thresholds.
- No authentication or role-based approvals.
- Session context is not persistent across resets.
- Existing trials are not automatically cancelled following lot compromise or supersession.
- Pending-state negation handling requires further refinement.
- No LLM or RAG implementation in Phase I.

## Proposed Phase II Enhancements

- Retrieval-augmented generation for seed-bank protocols with citations.
- Enhanced conversational understanding and context management.
- Viability trend analysis and visualization.
- Role-based access and approval workflows.
- Enhanced reporting and operational monitoring.

## AI Assistance and Academic Integrity

AI assistance is documented in [AI_ASSISTANCE.md](AI_ASSISTANCE.md).

Individual technical contributions and declarations are documented in [CONTRIBUTIONS.md](CONTRIBUTIONS.md).

The application uses synthetic data and is intended for academic demonstration, not production seed-bank operations.
