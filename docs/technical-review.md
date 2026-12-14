# Review of supplied solution

| Reference claim or choice | Recommended refinement |
|---|---|
| Flink scoring job in diagram | Synchronous API scoring; asynchronous feature pipeline as in written walkthrough |
| Typical component latencies establish p99 | Measure end-to-end p99 under load and failures |
| All features are fresh from Redis | Version and freshness checks; handle concurrent attempts and cold starts |
| Checkpoints ensure no loss to Redis | Verify rewindable source and versioned/idempotent external writes |
| Blend model probability with arbitrary rule adjustments | Separate approved hard overrides and validated model decision policy; do not call uncalibrated composite a probability |
| Direct challenger traffic | Offline evaluation, shadow testing, approved limited canary and rollback |
| Complete outage defaults to approval | Explicit bounded risk-owner policy; do not implement blanket approval |
| Daily training ensures accuracy | Mature labels, temporal splits, selection bias checks, monitored promotion |
| Seven years universally required | Scenario-specific retention, legal and regulatory review |
| Iceberg delete guarantees GDPR | Coordinate physical cleanup, snapshots, backups, legal holds and access |
| Glacier still queryable | Archive controlled copies and plan restores; avoid moving active table files blindly |
| Model accuracy and throughput guaranteed | Unverified objectives, measure and report |

No production fraud thresholds or real payment data are provided. The educational prototype models decision integrity with synthetic policy/model verdicts, not actual fraud classification.
