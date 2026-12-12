# Session 4 – Basic pipeline and first baseline metrics

- **Date**: 2026-12-12
- **Status**: Completed

## What was done

- Loader validated: full snapshot loaded into DuckDB, second run is a no-op
  (idempotency, NFR2).
- dbt staging models added for the 5 Olist tables (`stg_customers`,
  `stg_sellers`, `stg_products`, `stg_orders`, `stg_order_items`), with
  deduplication by `source_lsn` and removal of deleted rows.
- 21 data quality tests added (`not_null`, `unique`, `relationships`,
  `accepted_values`). `dbt build` → PASS=26, WARN=0, ERROR=0.
- Change simulator written (`ingestion/simulator/simulate_changes.py`) to
  inject realistic CDC events (inserts + updates) into PostgreSQL.
- End-to-end latency measured on 20 events: avg 1.59 s, median 1.48 s,
  p95 3.10 s (loader in micro-batch mode, 0.5 s polling).
- Raw layer contract documented (`docs/architecture.md`) and ADR 0003 added.
- Port conflict with a native PostgreSQL 18 fixed by exposing the container
  on `POSTGRES_PORT=5433`.

## What is next (session 5)

- Star schema: `fact_order_items` + `dim_customer`, `dim_product`,
  `dim_seller`, `dim_date`.
- Naming convention ADR (`fact_order_items` vs `fct_orders`).
- Product category translation (`product_category_name_translation.csv`).