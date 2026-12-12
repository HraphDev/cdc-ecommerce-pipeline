# CDC E-commerce Pipeline → Analytics Warehouse

End-to-end **Change Data Capture (CDC)** pipeline replicating near-real-time changes from a transactional e-commerce database into an analytics warehouse, modeled with a dbt **star schema** and exposed through a **Metabase dashboard**.

> Academic project — **PFA B05** — Data Engineering / Big Data / BI.
> **Author:** Achraf (HraphDev)

---

## 📊 Dashboard Preview

*(Add a screenshot of your Metabase dashboard here!)*
> Take a screenshot of your final "E-commerce Sales Overview" dashboard and save it as `docs/dashboard.png`. Then replace this line with `![Dashboard](docs/dashboard.png)`.

---

## 1. Overview

Modern e-commerce platforms keep orders, customers, and products in a transactional database, but rarely expose them for analytics. This project builds a reliable, near-real-time pipeline that:

1. **Captures** every INSERT / UPDATE / DELETE on the source DB (CDC).
2. **Streams** those events through Apache Kafka.
3. **Loads** them into a DuckDB analytical warehouse (idempotent micro-batch).
4. **Transforms** them with dbt into a **star schema** (facts + dimensions).
5. **Serves** the data to Metabase via a PostgreSQL Serving Layer.
6. **Exposes** business KPIs (revenue, orders, top categories) on a dashboard.

---

## 2. Architecture

```text
┌─────────────────────────────────────────────────────────────────────────┐
│                        SOURCE  (transactional)                          │
│  PostgreSQL 16  ──  tables: orders, order_items, customers,             │
│                     products, sellers                                   │
│  Replication: logical (wal_level = logical)                             │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ WAL stream (pgoutput)
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     CDC  (Debezium Postgres Connector)                  │
│  • snapshots the tables once, then tails the WAL                        │
│  • emits one event per row change (r=read, c=create, u=update, d=delete)│
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ JSON events
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        STREAMING  (Apache Kafka)                        │
│  topics:  cdc.public.orders  cdc.public.customers  ...                  │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ consumer
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                 LOADER  (Python confluent-kafka)                        │
│  • writes raw events into warehouse.raw_<table>                         │
│  • idempotent append (INSERT OR IGNORE) with PK (partition, offset)     │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│             WAREHOUSE  (DuckDB)                                         │
│  raw_* tables → dbt staging (deduplication) → dbt marts (star schema)   │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ Python Export Script
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                 SERVING LAYER  (PostgreSQL)                             │
│  Copies the marts to the `analytics` schema for fast BI querying        │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ SQL
                                   ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                 RESTITUTION  (Metabase)                                 │
│  Dashboard: E-commerce Sales Overview                                   │
└─────────────────────────────────────────────────────────────────────────┘
