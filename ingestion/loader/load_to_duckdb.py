"""Micro-batch loader: Kafka (Debezium events) -> DuckDB raw layer.

Reads every new event from the cdc.public.* topics and appends it to raw_<table>.
Idempotent: (kafka_partition, kafka_offset) is the primary key, and each run
resumes after the last offset already stored.

Usage:
    python ingestion/loader/load_to_duckdb.py           # load new events
    python ingestion/loader/load_to_duckdb.py --reset   # drop raw tables and reload all

Do not run it while dbt (or anything else) has the DuckDB file open.
"""
import argparse
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import duckdb
from confluent_kafka import Consumer, TopicPartition

BOOTSTRAP = "localhost:29092"
TOPIC_PREFIX = "cdc.public"
DB_PATH = Path(__file__).resolve().parents[2] / "data" / "warehouse.duckdb"
BATCH_SIZE = 5000
EPOCH = datetime(1970, 1, 1)

# Source columns of each table (names follow the Olist CSV files).
TABLES = {
    "customers": [
        ("customer_id", "VARCHAR"),
        ("customer_unique_id", "VARCHAR"),
        ("customer_zip_code_prefix", "INTEGER"),
        ("customer_city", "VARCHAR"),
        ("customer_state", "VARCHAR"),
    ],
    "products": [
        ("product_id", "VARCHAR"),
        ("product_category_name", "VARCHAR"),
        ("product_name_lenght", "INTEGER"),
        ("product_description_lenght", "INTEGER"),
        ("product_photos_qty", "INTEGER"),
        ("product_weight_g", "INTEGER"),
        ("product_length_cm", "INTEGER"),
        ("product_height_cm", "INTEGER"),
        ("product_width_cm", "INTEGER"),
    ],
    "sellers": [
        ("seller_id", "VARCHAR"),
        ("seller_zip_code_prefix", "INTEGER"),
        ("seller_city", "VARCHAR"),
        ("seller_state", "VARCHAR"),
    ],
    "orders": [
        ("order_id", "VARCHAR"),
        ("customer_id", "VARCHAR"),
        ("order_status", "VARCHAR"),
        ("order_purchase_timestamp", "TIMESTAMP"),
        ("order_approved_at", "TIMESTAMP"),
        ("order_delivered_carrier_date", "TIMESTAMP"),
        ("order_delivered_customer_date", "TIMESTAMP"),
        ("order_estimated_delivery_date", "TIMESTAMP"),
    ],
    "order_items": [
        ("order_id", "VARCHAR"),
        ("order_item_id", "INTEGER"),
        ("product_id", "VARCHAR"),
        ("seller_id", "VARCHAR"),
        ("shipping_limit_date", "TIMESTAMP"),
        ("price", "DECIMAL(10,2)"),
        ("freight_value", "DECIMAL(10,2)"),
    ],
}

# Columns added by the pipeline (the raw layer contract).
META_COLUMNS = [
    ("op", "VARCHAR"),
    ("source_ts", "TIMESTAMP"),
    ("ingested_at", "TIMESTAMP"),
    ("source_lsn", "BIGINT"),
    ("kafka_partition", "INTEGER"),
    ("kafka_offset", "BIGINT"),
]


def create_table(con, table):
    columns = TABLES[table] + META_COLUMNS
    definition = ", ".join(f"{name} {typ}" for name, typ in columns)
    con.execute(
        f"CREATE TABLE IF NOT EXISTS raw_{table} "
        f"({definition}, PRIMARY KEY (kafka_partition, kafka_offset))"
    )


def convert(value, typ):
    """Debezium sends timestamps as microseconds and decimals as strings."""
    if value is None:
        return None
    if typ == "TIMESTAMP":
        return EPOCH + timedelta(microseconds=value)
    if typ.startswith("DECIMAL"):
        return Decimal(value)
    return value


def build_row(table, event, offset, ingested_at):
    import json  # local import keeps the top of the file short

    op = event["op"]
    data = event["before"] if op == "d" else event["after"]
    source = event["source"]
    values = [convert(data.get(name), typ) for name, typ in TABLES[table]]
    source_ts = EPOCH + timedelta(milliseconds=source["ts_ms"])
    return values + [op, source_ts, ingested_at, source.get("lsn"), 0, offset]


def flush(con, sql, batch):
    con.execute("BEGIN")
    con.executemany(sql, batch)
    con.execute("COMMIT")


def load_table(con, table):
    import json

    topic = f"{TOPIC_PREFIX}.{table}"
    raw = f"raw_{table}"
    last = con.execute(
        f"SELECT max(kafka_offset) FROM {raw} WHERE kafka_partition = 0"
    ).fetchone()[0]

    consumer = Consumer(
        {
            "bootstrap.servers": BOOTSTRAP,
            "group.id": "duckdb-loader",
            "enable.auto.commit": False,
        }
    )
    try:
        low, high = consumer.get_watermark_offsets(TopicPartition(topic, 0), timeout=10)
        start = low if last is None else last + 1
        if start >= high:
            print(f"{table}: nothing new")
            return 0

        consumer.assign([TopicPartition(topic, 0, start)])
        placeholders = ", ".join(["?"] * (len(TABLES[table]) + len(META_COLUMNS)))
        sql = f"INSERT OR IGNORE INTO {raw} VALUES ({placeholders})"
        ingested_at = datetime.now(timezone.utc).replace(tzinfo=None)

        batch, written, idle = [], 0, 0
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                idle += 1
                if idle >= 30:
                    raise RuntimeError(f"{topic}: no message for 30 s, stopping")
                continue
            idle = 0
            if msg.error():
                raise RuntimeError(str(msg.error()))

            offset = msg.offset()
            if msg.value() is not None:
                event = json.loads(msg.value())
                batch.append(build_row(table, event, offset, ingested_at))
            if len(batch) >= BATCH_SIZE:
                flush(con, sql, batch)
                written += len(batch)
                batch = []
                print(f"{table}: {written} rows written (offset {offset} of {high - 1})")
            if offset >= high - 1:
                break

        if batch:
            flush(con, sql, batch)
            written += len(batch)
        print(f"{table}: {written} new rows")
        return written
    finally:
        consumer.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="drop raw tables and reload everything")
    args = parser.parse_args()

    con = duckdb.connect(str(DB_PATH))
    for table in TABLES:
        if args.reset:
            con.execute(f"DROP TABLE IF EXISTS raw_{table}")
        create_table(con, table)

    for table in TABLES:
        load_table(con, table)

    print("\nSummary (rows per operation type):")
    for table in TABLES:
        rows = con.execute(
            f"SELECT op, count(*) FROM raw_{table} GROUP BY op ORDER BY op"
        ).fetchall()
        print(f"  raw_{table}: {dict(rows)}")
    con.close()


if __name__ == "__main__":
    main()