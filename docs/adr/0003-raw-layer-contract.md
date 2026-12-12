# ADR 0003 – Raw layer contract

- **Status**: Accepted
- **Date**: 2026-12-12
- **Context**: Session 4 of the PFA B05 project (basic CDC pipeline).

## Context

The CDC pipeline writes events from PostgreSQL into DuckDB through Debezium,
Kafka and a Python loader. We need a stable, documented contract for the raw
layer so that:

- the dbt staging models can rely on a known schema,
- the loader can be replayed safely (idempotency),
- future contributors understand what "raw" means in this project.

## Decision

1. **Append-only event log.** Each `raw_<table>` stores **one row per CDC
   event**, including snapshots (`r`), inserts (`c`), updates (`u`) and
   deletes (`d`). No update, no delete, no upsert.

2. **Composite primary key `(kafka_partition, kafka_offset)`.** Kafka
   guarantees uniqueness per `(partition, offset)`. This is what makes
   `INSERT OR IGNORE` idempotent, and therefore what gives the pipeline
   its **at-least-once + idempotent write** delivery guarantee (NFR2).

3. **CDC metadata columns** are added by the loader:
   `op`, `source_ts`, `ingested_at`, `source_lsn`, `kafka_partition`,
   `kafka_offset`. Business columns keep their original names.

4. **Deletes are preserved** as `op = 'd'` rows with the `before` values.
   They are removed later in the staging layer, not in the raw layer, so
   that the raw layer remains a faithful audit log.

5. **Type conversions happen once, in the loader**: microsecond timestamps
   from Debezium become `TIMESTAMP`; decimal prices become `DECIMAL(10,2)`.
   Downstream models never have to know about Debezium's encoding.

## Consequences

- **Positive**: the raw layer is replayable and auditable. dbt models are
  simple and deterministic. Idempotency is enforced by the database.
- **Negative**: raw tables grow indefinitely. A retention policy will be
  added in a later session (out of scope for session 4).
- **Neutral**: the loader must be the only writer on the DuckDB file;
  dbt and the loader must not run at the same time.

## Alternatives considered

- **Upsert directly into `raw_*` (state table)**: rejected because it
  loses the CDC history and prevents replay.
- **Use `source_lsn` as primary key**: rejected because LSN is not
  guaranteed unique across failovers or multiple sources; Kafka's
  `(partition, offset)` is stable per topic.