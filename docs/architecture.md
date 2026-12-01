
---

# B. Version longue pour `docs/architecture.md`

```markdown
# Target Architecture v1 — CDC E-commerce Pipeline

> Status: **draft v1** — validated at Séance 2.
> Scope: end-to-end pipeline from PostgreSQL to Metabase dashboard.

---

## 1. Goals & non-goals

### Goals
- Near-real-time replication (< 10 s end-to-end lag) of every change in the
  source database.
- A **star schema** consumable by any BI tool without joins on raw tables.
- Deterministic, idempotent loads (safe replays).
- Reproducible locally with a single `make up`.
- Data-quality and freshness checks that fail loudly.

### Non-goals (v1)
- Exactly-once semantics across the whole chain (we do *at-least-once* +
  idempotent sink).
- Multi-tenant / multi-region deployment.
- Streaming transformations (Flink, ksqlDB) — dbt batch is enough at our scale.
- Historical schema evolution beyond additive changes.

---

## 2. Global data flow

```text
   ┌─────────────┐     1. WAL      ┌────────────┐
   │ PostgreSQL  │ ───────────────▶│ Debezium   │
   └─────────────┘                 └─────┬──────┘
                                         │ 2. produce
                                         ▼
                                   ┌────────────┐
                                   │   Kafka    │  topics: cdc.public.<table>
                                   └─────┬──────┘
                                         │ 3. consume
                                         ▼
                                   ┌────────────┐
                                   │   Loader   │  → warehouse.raw_<table>
                                   └─────┬──────┘
                                         │ 4. write
                                         ▼
                                   ┌────────────┐
                                   │ Warehouse  │  DuckDB / ClickHouse
                                   └─────┬──────┘
                                         │ 5. dbt build
                                         ▼
                                   ┌────────────┐
                                   │  Metabase  │
                                   └────────────┘