# CDC E-commerce Pipeline → Analytics Warehouse

End-to-end **Change Data Capture (CDC)** pipeline replicating near-real-time
changes from a transactional e-commerce database into an analytics warehouse,
with a dbt star schema and a BI dashboard on top.

> Academic project — **PFA B05** — Data Engineering / Big Data / BI.

---

## 1. Overview

Modern e-commerce platforms keep orders, stock and customers in a
transactional database, but rarely expose them for analytics. This project
builds a reliable pipeline that:

1. **Captures** every INSERT / UPDATE / DELETE on the source DB (CDC).
2. **Streams** those events through a message bus.
3. **Loads** them into an analytics warehouse.
4. **Transforms** them with dbt into a **star schema** (facts + dimensions).
5. **Exposes** business KPIs (sales, stock, customers) on a dashboard.

---

## 2. Architecture

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                        SOURCE  (transactional)                          │
│  PostgreSQL 15  ──  tables: orders, order_items, customers,             │
│                     products, sellers, payments, ...                    │
│  Replication: logical (wal_level = logical)                             │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ WAL stream (pgoutput)
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     CDC  (Debezium Postgres Connector)                  │
│  • snapshots the tables once, then tails the WAL                        │
│  • emits one event per row change (c=create, u=update, d=delete)        │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ JSON events
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        STREAMING  (Apache Kafka)                        │
│  topics:  cdc.public.orders  cdc.public.customers  ...                  │
│  schema:  { op, before, after, source, ts_ms }                          │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ consumer
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                 LOADER  (Python / Kafka Connect sink)                   │
│  • writes raw events into warehouse.raw_<table>                         │
│  • idempotent upsert / append with dedup key                            │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│             WAREHOUSE  (DuckDB or ClickHouse)                           │
│                                                                         │
│  raw schema        →  dbt staging  →  dbt marts  (star schema)          │
│  raw_orders            stg_orders      fct_orders                       │
│  raw_customers         stg_customers   dim_customers                    │
│  raw_products          stg_products    dim_products                     │
│  ...                   ...             dim_date                         │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ SQL
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                 RESTITUTION  (Metabase / Superset)                      │
│  dashboards: Sales, Stock, Customers                                    │
└─────────────────────────────────────────────────────────────────────────┘