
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

## Raw layer contract

The raw layer is the boundary between the ingestion pipeline (CDC) and the
analytics layer (dbt). It is written by `ingestion/loader/load_to_duckdb.py`
and read by the dbt staging models. This contract is stable and versioned:
any change is recorded in an ADR.

### Storage

- One DuckDB table per captured PostgreSQL table: `raw_customers`,
  `raw_products`, `raw_sellers`, `raw_orders`, `raw_order_items`.
- Schema: `main`.
- Append-only: existing rows are never updated or deleted. The table is an
  event log, not a state snapshot.

### Columns

Each raw table contains:

1. **Business columns** – the original columns of the PostgreSQL table,
   with the same names and (converted) types.
2. **CDC metadata columns** – added by the loader:

| Column            | Type        | Origin                          | Purpose                                              |
|-------------------|-------------|---------------------------------|------------------------------------------------------|
| `op`              | `VARCHAR`   | Debezium `op`                   | `r` snapshot, `c` create, `u` update, `d` delete     |
| `source_ts`       | `TIMESTAMP` | Debezium `source.ts_ms`         | Event timestamp on the source (µs → seconds)         |
| `ingested_at`     | `TIMESTAMP` | Loader `now()`                  | When the event was written to DuckDB                 |
| `source_lsn`      | `BIGINT`    | Debezium `source.lsn`           | PostgreSQL log sequence number (monotonic order)     |
| `kafka_partition` | `INTEGER`   | Kafka metadata                  | Partition of the source topic (PK with offset)       |
| `kafka_offset`    | `BIGINT`    | Kafka metadata                  | Offset of the message in the partition (PK with part)|

### Primary key and idempotency

The composite key `(kafka_partition, kafka_offset)` uniquely identifies an
event. The loader uses `INSERT OR IGNORE` on this key, which gives
**at-least-once delivery with idempotent writes** (NFR2 of the specification).

### Deletes

A delete is stored as a row with `op = 'd'` and the `before` values of the
row. It is kept in the raw layer for audit and replay; the staging models
remove it (see `docs/adr/0003-raw-layer-contract.md`).

### Guarantees

- **Append-only**: no update, no delete, no upsert in `raw_*`.
- **Idempotent**: replaying a Kafka offset range produces no duplicate rows.
- **Traceable**: every row can be linked back to a Kafka partition/offset
  and a PostgreSQL LSN.
- **Converted types**: Debezium microsecond timestamps are converted to
  `TIMESTAMP`, decimal prices to `DECIMAL(10,2)`.

### Downstream

Staging models (`stg_*`) are responsible for:

1. keeping only the latest version of each row (by `source_lsn`),
2. dropping rows whose latest operation is `d`,
3. renaming and casting columns for analytics.

The raw layer is **not** queried directly by marts or dashboards.