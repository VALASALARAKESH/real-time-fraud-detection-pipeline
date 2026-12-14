# Local validation

Command: `python -m unittest discover -s tests -v`.
Result: 12 tests passed (approval, hard override before model, stale/missing features, simulated timeout, missing policy, replay, conflicting payload, atomic rollback, persisted restart, invalid amount and invalid model verdict).

Command: `python src/scoring.py examples/scenarios.jsonl --output examples/decision-output.json`.
Result: 8 responses, 7 distinct decisions, 7 atomic outbox records. One duplicate request reused its original decision.

The mock verdicts do not measure model accuracy. No payment authorization, model training, cloud infrastructure, SQL execution, end-to-end deadline enforcement or scale tests were performed.
