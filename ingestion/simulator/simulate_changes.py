#!/usr/bin/env python3
"""
CDC change simulator for the Olist PostgreSQL source.

Olist is a static dataset: without a simulator, Debezium has nothing to capture
in real time. This script injects realistic changes into PostgreSQL so that the
CDC pipeline (Debezium -> Kafka -> loader -> DuckDB -> dbt) has real events to
process, and so that end-to-end latency can be measured (T0 is logged).

Each iteration runs in a single transaction and creates:
  1. a new customer   (sim-cust-<uuid>)
  2. a new order      (sim-order-<uuid>) for that customer
  3. a new order item (sim-item-<uuid>) for that order
  4. optionally, one status UPDATE on the order (to produce op='u' events)

Usage:
    python ingestion/simulator/simulate_changes.py --iterations 5 --interval 2
"""

import argparse
import os
import sys
import time
import uuid
from datetime import datetime, timezone

import psycopg
from dotenv import load_dotenv

# Allowed Olist order statuses (kept in sync with dbt accepted_values test).
ORDER_STATUSES = ["created", "approved", "invoiced", "processing",
                  "shipped", "delivered", "unavailable", "canceled"]


def get_connection():
    """Open a psycopg connection using values from .env (never hardcoded)."""
    load_dotenv()
    return psycopg.connect(
        host="localhost",
        port=os.getenv("POSTGRES_PORT"),
        user=os.getenv("POSTGRES_USER"),
        password=os.getenv("POSTGRES_PASSWORD"),
        dbname=os.getenv("POSTGRES_DB"),
    )


def log(message):
    """Print a UTC-timestamped line (T0 is what latency measurement needs)."""
    now = datetime.now(timezone.utc).isoformat()
    print(f"[{now}] {message}", flush=True)


def insert_customer(conn):
    """Insert one synthetic customer and return its id."""
    customer_id = f"sim-cust-{uuid.uuid4().hex[:16]}"
    conn.execute(
        """
        INSERT INTO customers
            (customer_id, customer_unique_id, customer_zip_code_prefix,
             customer_city, customer_state)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (customer_id, f"sim-unique-{customer_id[-8:]}", 13001, "Sao Paulo", "SP"),
    )
    log(f"INSERT customers  {customer_id}")
    return customer_id


def insert_order(conn, customer_id):
    """Insert one synthetic order for a given customer and return its id."""
    order_id = f"sim-order-{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    conn.execute(
        """
        INSERT INTO orders
            (order_id, customer_id, order_status, order_purchase_timestamp,
             order_approved_at, order_delivered_carrier_date,
             order_delivered_customer_date, order_estimated_delivery_date)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (order_id, customer_id, "created", now, now, None, None, now),
    )
    log(f"INSERT orders     {order_id}")
    return order_id


def insert_order_item(conn, order_id):
    """Insert one synthetic order item (needed for the future fact table)."""
    # product_id / seller_id must exist because of the Olist foreign keys:
    # pull one existing product and one existing seller from the warehouse.
    # Here we simply pick the first available ids from PostgreSQL.
    product_id = conn.execute("SELECT product_id FROM products LIMIT 1").fetchone()[0]
    seller_id = conn.execute("SELECT seller_id FROM sellers LIMIT 1").fetchone()[0]

    conn.execute(
        """
        INSERT INTO order_items
            (order_id, order_item_id, product_id, seller_id,
             shipping_limit_date, price, freight_value)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (order_id, 1, product_id, seller_id,
         datetime.now(timezone.utc).replace(tzinfo=None), 99.90, 12.50),
    )
    log(f"INSERT order_items {order_id}")


def update_order_status(conn, order_id):
    """Update an order status to generate a real op='u' CDC event."""
    new_status = ORDER_STATUSES[1]  # 'approved'
    conn.execute(
        "UPDATE orders SET order_status = %s WHERE order_id = %s",
        (new_status, order_id),
    )
    log(f"UPDATE orders     {order_id} -> {new_status}")


def run(iterations, interval):
    """Main loop: one atomic transaction per iteration."""
    log(f"Starting simulator: iterations={iterations}, interval={interval}s")
    for i in range(iterations):
        try:
            with get_connection() as conn:
                with conn.transaction():
                    customer_id = insert_customer(conn)
                    order_id = insert_order(conn, customer_id)
                    insert_order_item(conn, order_id)
                    if i % 2 == 0:  # half iterations also produce an UPDATE
                        update_order_status(conn, order_id)
            log(f"Iteration {i + 1}/{iterations} committed")
        except psycopg.Error as exc:
            print(f"ERROR during iteration {i + 1}: {exc}", file=sys.stderr)
            sys.exit(1)
        if i < iterations - 1:
            time.sleep(interval)
    log("Simulator finished")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=3,
                        help="number of simulated change cycles (default: 3)")
    parser.add_argument("--interval", type=float, default=2.0,
                        help="seconds between two cycles (default: 2.0)")
    args = parser.parse_args()
    run(args.iterations, args.interval)


if __name__ == "__main__":
    main()