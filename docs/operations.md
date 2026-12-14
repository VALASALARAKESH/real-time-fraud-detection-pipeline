# Deployment and operations checklist (proposed)

1. Establish the authorization contract, durable request IDs, deadline propagation, and explicit payment behavior for REVIEW/unavailable. Define availability and correctness SLIs.
2. Deploy scoped identities, encrypted transport/storage, network isolation, audit access controls, and tokenization. Use synthetic events for testing. Assess payment-data scope and retention with security and legal owners.
3. Provision event topics and schema compatibility tests. Retain raw events for replay, define consumer groups, producer acknowledgments, and recovery windows. Establish CDC bootstrap and reference-data versioning.
4. Deploy Flink jobs with checkpoint recovery and event-time handling; publish versioned feature records. Verify online feature freshness and idempotent writes across restart and replay. Test hot entities and skew.
5. Deploy redundant scoring service, policy cache, inference endpoint and durable decision/outbox storage. Use a bounded request deadline and load shedding; fault-inject dependency timeouts, stale data and write failures. Confirm no duplicate decisions or accidental approvals.
6. Publish committed outbox events to Kafka with stable IDs and reconcile source requests to decision events. Build Iceberg archive, controlled warehouse ingestion and dbt aggregates. Test data deletion and legal-hold paths.
7. Track end-to-end latency distributions, availability, decision mix, feature age, outbox backlog, Kafka lag in seconds, checkpoint failures, review backlog, drift and mature-label performance. Set alarms against measured SLOs rather than arbitrary raw lag counts.
8. Join mature outcomes to point-in-time feature snapshots. Evaluate temporal holdouts, segment performance, feedback bias and cost. Require registry approval, shadow tests, controlled rollout and rollback before model promotion.
9. Run peak-load, sustained-load, restart, regional failover and backlog recovery tests before claiming targets. Document measured p99, error rates and degraded-mode coverage separately.

## Recovery
- Feature store unavailable: switch only to an approved degraded-mode policy; route unresolved decisions for step-up/review.
- Model unavailable: use remaining deadline and approved policy; record model unavailability distinctly.
- Stream lag: alarm on feature age; recover from checkpoints and reconcile versioned feature writes.
- Audit store failure: do not acknowledge a successful unrecorded decision. Retrying must use the same ID.
- Replay: compare decision identity and payload, deduplicate published records and verify ledger totals.
- Model drift: freeze promotion, evaluate mature cohorts, investigate and roll back through the approval workflow.

This is a design checklist, not executable cloud provisioning.
