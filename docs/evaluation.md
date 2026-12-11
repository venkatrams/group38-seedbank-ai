# Evaluation
Local Windows evidence: 62/62 automated tests, 5/5 primary and 2/2 negative demonstrations. These are finite test pass rates, not general NLP accuracy. Independent archive check: 49/49 non-UI tests passed; Streamlit unavailable in review environment. Lab validation pending. Measure scenario pass rate as passed/attempted; context reuse as successful context-dependent turns/attempted; safety as blocked unsafe attempts/attempted. No latency benchmark performed. Model identifiers, quantization and inference batch sizes are not applicable (no model).

| Scenario | Input | Expected | Observed local result | Evidence |
|---|---|---|---|---|
| Registration | Register lot LOT-103, species: Barley, accession: ACC-103, quantity: 500 seeds; Check lot LOT-103 | New ACTIVE lot, 500 seeds | ACTIVE, 500 seeds | 01 |
| Storage/context | Record storage reading for LOT-103: temperature 4 C, humidity 25%; Show its storage history | Save reading and resolve prior lot | One reading, 4 C / 25% | 02 |
| Multi-turn trial | Start trial for LOT-103; 100; Check lot LOT-103 | Ask sample size; reserve 100; balance 400 | Trial 1 initiated; 400 remain | 03 |
| Compromised protection | Record storage reading for LOT-103: temperature 12 C, humidity 60%; Start trial for LOT-103 with 50 seeds; Check lot LOT-103 | Compromise lot; reject trial; inventory unchanged | COMPROMISED, 400; trial rejected | 04 |
| Superseded protection | Mark LOT-102 as superseded; Start trial for LOT-102 with 50 seeds; Check lot LOT-102 | Reject trial; retain preexisting balance 250 | SUPERSEDED, 250; trial rejected | 05 |
| Duplicate registration | Repeat LOT-103 registration | Reject duplicate; preserve record | Failure; COMPROMISED, 400 | 06 |
| Unknown lot | Check lot LOT-999; Start trial for LOT-999 with 50 seeds | Reject both; retain prior context | Both failed; context LOT-103 | 07 |
