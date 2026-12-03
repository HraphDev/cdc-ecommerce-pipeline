# Session 2: Specification, Backlog and Architecture

Project B05: CDC pipeline to an analytics warehouse for an e-commerce platform.
Student: [your name]. Supervisor: Pr. Nassim Bout. Date: [date].

## Delivered

1. **Requirements:** 11 functional requirements (FR1 to FR11) and 5 non-functional requirements (NFR1 to NFR5), covering loading, capture, streaming, transformation, quality and freshness checks, dashboard and reproducibility. Validated by the supervisor.
2. **State of the art:** comparison of batch ETL, ELT and CDC; comparison of query-based, trigger-based and log-based CDC; justification of each technology choice.
3. **Prioritized backlog:** 17 items (B1 to B17) ranked with MoSCoW. The Must items form the MVP expected in Session 6.
4. **Target architecture v1:** PostgreSQL, Debezium, Kafka, Python loader, DuckDB warehouse (raw layer), dbt (staging and star schema), Metabase. The architecture draft is in `docs/architecture.md`.

## Main decisions

| Layer | Choice | Alternative kept as option |
| --- | --- | --- |
| Source | PostgreSQL | MySQL |
| CDC | Debezium (log-based) | none |
| Bus | Apache Kafka | none |
| Warehouse | DuckDB | ClickHouse |
| Transformation | dbt | none |
| Dashboard | Metabase | Superset |

- Delivery guarantee: at-least-once, with an idempotent loader.
- Interface between lots: a raw layer contract (original columns plus `op`, `source_ts`, `ingested_at` and the source log position).
- Topic naming: `cdc.public.<table>`.

## Evaluation plan

End-to-end latency, throughput, correctness (row counts and sums against the source), resilience after restarts, and quality (dbt tests and freshness).

## Open points

- Olist has no stock data: create a synthetic inventory table in the source, or limit the stock indicator to a derived measure.
- DuckDB accepts only one writing process at a time, while the loader writes and dbt and Metabase read.
- To verify in a prototype: whether Metabase can connect to DuckDB in our setup. ClickHouse or Superset are the fallbacks.

## Next steps (Session 3)

- Operational Docker environment.
- Dataset loaded into PostgreSQL.
- First module: CDC capture with Debezium and Kafka.