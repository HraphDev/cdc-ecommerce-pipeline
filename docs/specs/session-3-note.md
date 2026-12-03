# Session 3: Operational Environment

Project B05: CDC pipeline to an analytics warehouse for an e-commerce platform.
Student: [your name]. Supervisor: Pr. Nassim Bout.

## Delivered

1. **Project skeleton:** Git repository with the agreed structure (ingestion, warehouse, dashboard, docs, tests), README and architecture draft.
2. **Docker environment:** `docker-compose.yml` starts PostgreSQL 16 (logical replication enabled), Apache Kafka 3.8 (KRaft mode) and Kafka Connect with Debezium 2.7.
3. **Dataset access:** the Olist Brazilian E-commerce dataset (5 tables: customers, orders, order_items, products, sellers) is loaded into PostgreSQL. Row counts match the source files: 99,441 customers, 99,441 orders, 112,650 order items, 32,951 products, 3,095 sellers.
4. **First module (Lot 1, CDC capture):** a Debezium connector captures changes on the `orders` table and publishes them on the Kafka topic `cdc.public.orders`.

## Demonstration

An `UPDATE` of one order status in PostgreSQL (`delivered` to `canceled`) produced an event with `"op":"u"`, containing the row before and after the change and the position in the transaction log. A sample is saved in `docs/specs/sample-cdc-event.json`.

## Issues and decisions

- **Memory:** the first full snapshot of all tables was killed by Docker (out-of-memory, Docker limited to 1.9 GB). Docker is now set to 4 GB, and each container has a memory cap.
- **Connector mode:** for this demo the connector uses `snapshot.mode=no_data` and captures only `orders`. The full snapshot of all five tables is planned for the loader work.

## Next steps (Session 4)

- Capture all five tables, with a full initial snapshot.
- Write the change simulator.
- First dbt staging models on DuckDB.
- First latency measurement.