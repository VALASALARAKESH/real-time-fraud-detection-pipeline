# Real-Time Fraud Detection Pipeline

Payment fraud system design and local educational prototype. This is a design study, not a deployed payment service or a trained fraud model. All examples use synthetic identifiers and mocked decisions.

![Original reference architecture](assets/architecture.png)

## Business problem
A payment service must obtain a fraud decision before authorization. Heavy feature computation, analytics and model training must not occupy the critical path. The interview scenario targets 50,000 transactions/s at peak, 200 ms p99 response time, 99.99% availability, FNR below 0.1%, FPR below 2%, and a seven-year audit retention requirement. These are unverified design objectives, not achieved benchmarks or universal legal obligations.

## Architecture
The supplied diagram depicts a Flink scoring pipeline; the supplied written walkthrough instead places scoring behind a synchronous API. This repository selects the latter and uses Kafka/Flink asynchronously for feature generation. A payment decision is separate from final payment authorization or settlement.

```mermaid
flowchart LR
    P[Payment service] --> A[API gateway]
    A --> S[Scoring service]
    S --> R[Online feature store: Redis]
    S --> M[Model endpoint: SageMaker]
    S --> V[Versioned rules cache]
    D[DynamoDB rules] -. refresh .-> V
    S --> L[(Durable decision + outbox)]
    L --> S
    S -->|decision response| P
    L --> K[Kafka decision events]
    P --> T[Kafka transaction events]
    T --> F[Flink feature processing]
    F --> R
    K --> I[(S3 / Iceberg)]
    I --> W[Snowflake / dbt]
    W --> B[Looker dashboards]
    I --> H[Spark historical features]
    H --> R
    O[Confirmed outcomes] --> J[Point-in-time training dataset]
    I --> J
    J --> E[Train and evaluate]
    E --> G[Model registry and approval]
    G -. approved deployment .-> M
```

The decision/outbox store is an additional design component. The diagram's asynchronous features can lag behind incoming transactions; the scoring service checks freshness and uses an explicitly approved degraded-mode policy. Strong concurrent attempt limits, if required, need a bounded atomic online operation, not a read of a stale streaming counter. Avoid double counting the current attempt when reconciling online and streaming features.

## Data flow and tool responsibilities
| Component | Responsibility |
|---|---|
| Payment service / gateway | authenticated request, request ID, deadline, response |
| Scoring service | coordinate rules, feature lookup, inference, decision persistence |
| PostgreSQL / Debezium | approved profile and merchant reference changes via CDC |
| Kafka / Schema Registry | durable event transport, compatibility and replay |
| Flink | event-time windows, deduplication, feature version publication |
| Redis | online feature serving; feature timestamp and version |
| DynamoDB | versioned policy distribution and refresh |
| SageMaker / ONNX Runtime | model inference alternatives; shadow tests and controlled rollout |
| S3 / Iceberg | governed decisions, feature snapshots and outcomes |
| Spark | historical features and training dataset construction |
| Snowflake / dbt / Looker | analytical transformations and reporting |
| Airflow / MLflow | workflow scheduling and model lifecycle approval |
| Prometheus / Grafana | latency, freshness, availability and quality monitoring |
| Great Expectations / DataHub | optional data quality and lineage tooling |

## Critical-path budget
Illustrative allocation only, not additive measured percentiles. Gateway and routing 15 ms, orchestration and local rules 15 ms, feature access 25 ms, inference 75 ms, durable decision write 35 ms, response and headroom 35 ms = 200 ms. Use a single propagated absolute deadline and measured end-to-end percentiles; enforce component timeouts, bulkheads and bounded retries only when idempotent and time permits. Report healthy and degraded responses separately. Provision for peak load and dependency saturation; do not infer p99 from typical timings. A payment retry must reuse the original request ID and reject conflicting payloads.

## Features and event semantics
Streaming feature examples: recent attempt counts, recent spending totals, device consistency and historical context. Historical aggregates are computed offline and published with version, event-time cutoff and freshness metadata. New accounts have explicit missing-history indicators and separately evaluated cold-start handling. Feature writes must be idempotent or version-guarded; checkpointing alone cannot guarantee Redis side effects. Define late-event corrections, expiry, ordering and replay. Partition keys depend on entity grain; repartition to compute customer, card-token and merchant features separately. No sensitive payment data or live thresholds are included in this repository.

## Decision and failure semantics
Evaluate approved hard policy first. Retrieve fresh features and call the model within the remaining deadline. Return APPROVE, DECLINE or REVIEW as a fraud recommendation, not a settlement. Unknown model outputs, missing features and simulated timeouts use REVIEW in the demo. In production the meaning of review/step-up/hold must be coordinated with the payment protocol and business risk owners; do not silently approve everything on outage. Persist decision and audit outbox atomically before responding; asynchronous publisher may deliver duplicates so consumers deduplicate by stable event ID. A storage failure must not create an unlogged successful response. The demo serializes transactions in SQLite for clarity, which is not a scalable online architecture and has no enforced real-time deadline.

## Model feedback and evaluation
Confirmed chargebacks, disputes and analyst outcomes arrive later than the original decision. Join by transaction ID to the immutable scoring-time feature snapshot and preserve outcome event time and observation cutoff. Unknown labels are not legitimate labels. Use label maturity windows, temporal holdouts and bias analysis (declined transactions may never have observed outcomes). FNR = FN/(FN+TP); FPR = FP/(FP+TN). Define how REVIEW is evaluated and report denominators, cost-weighted loss and coverage. Begin with shadow scoring; evaluate a limited approved canary only after offline checks, operational safeguards and rollback criteria. A challenger in shadow mode does not influence payment decisions. Daily retraining is an optional cadence, not automatic promotion. Avoid oscillating policies by using versioned rollout, monitored impact, explicit approval and controlled changes.

## Security, governance and retention
Use tokenized synthetic IDs in examples; avoid PAN, CVV, secrets and unnecessary personal data. Tokenization alone does not establish PCI compliance. Apply access controls, encryption, audit access logging, retention schedules and legal-hold procedures. Seven years is the exercise's assumption, not a universal PCI DSS or GDPR requirement. Iceberg row deletion is not necessarily immediate physical erasure: snapshots, backups, replicas and archives require coordinated lifecycle management. Do not archive active table files into storage classes that the query engine cannot read without restoration. See the operations guide for deployment checks.

## Capacity planning
At 10,000 transactions/s sustained, 864 million transactions/day. At 50,000/s peak and 1 KB per input event, 50 MB/s ingress before protocol overhead. At 10,000/s sustained, roughly 864 GB/day for that single event stream; decisions, features and replicas add volume. A 200 ms average service time at 50,000/s would imply about 10,000 concurrent requests by Little's law; p99 is not the mean, so use measured mean for actual sizing. Benchmark individual partitions, hot keys, inference capacity and recovery catch-up. 99.99% availability corresponds to about 4.32 minutes per 30-day month if measured continuously, but a successful response and a useful fraud decision need separate SLIs.

## Local demo
Python 3.10+; standard library only. No cloud resources or credentials needed.

```bash
python src/scoring.py examples/scenarios.jsonl --output examples/decision-output.json
python -m unittest discover -s tests -v
```

The fixtures exercise mock approval, decline, review, dependency failure, stale feature data and replay. The local transaction store atomically writes the decision and an outbox record. It does not actually send Kafka messages or call a model. The JSON schema is a proposed input contract; the prototype only validates selected fields. No fraud detection performance can be inferred from these fixtures.

## Files
- `assets/`: supplied original WebP and a lossless PNG conversion.
- `config/`: logical Kafka topics and transaction JSON schema.
- `examples/`: synthetic input and actual local decision output.
- `src/`, `tests/`: local decision protocol and tests.
- `sql/`: illustrative analytical queries against proposed warehouse tables.
- `docs/`: operations, technical review and validation.

## References and attribution
Architecture and scenario: user-supplied Real-Time Fraud Detection Pipeline reference diagram and walkthrough (tutorial source as provided; redistribution rights must be checked). Original explanatory documentation and local example code in this package are newly written. The full supplied tutorial text is not republished.

Official technical references:
- [Flink fault tolerance and connector guarantees](https://nightlies.apache.org/flink/flink-docs-stable/docs/connectors/table/overview/)
- [SageMaker shadow deployments](https://docs.aws.amazon.com/sagemaker/latest/dg/model-shadow-deployment.html)
- [SageMaker production variants](https://docs.aws.amazon.com/sagemaker/latest/dg/model-ab-testing.html)
- [Iceberg maintenance and snapshot expiration](https://iceberg.apache.org/docs/latest/maintenance/)

## Status
Local Python prototype tested. Kafka, Flink, Redis, SageMaker, DynamoDB, Iceberg, Snowflake, SQL queries and deployment are design examples only, not integration-tested. No live repository or cloud resources were created. Do not claim production performance, model accuracy or compliance based on this project.
