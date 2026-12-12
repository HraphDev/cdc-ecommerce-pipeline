import duckdb

con = duckdb.connect('data/warehouse.duckdb', read_only=True)

print("=== sim customers ===")
for r in con.execute("""
    SELECT customer_id, op, source_ts, kafka_offset
    FROM raw_customers
    WHERE customer_id LIKE 'sim-%'
    ORDER BY kafka_offset DESC
    LIMIT 3
""").fetchall():
    print(r)

print("=== sim orders ===")
for r in con.execute("""
    SELECT order_id, order_status, op, source_ts, kafka_offset
    FROM raw_orders
    WHERE order_id LIKE 'sim-%'
    ORDER BY kafka_offset DESC
    LIMIT 5
""").fetchall():
    print(r)

print("=== sim order_items ===")
for r in con.execute("""
    SELECT order_id, order_item_id, price, op
    FROM raw_order_items
    WHERE order_id LIKE 'sim-%'
    ORDER BY kafka_offset DESC
    LIMIT 3
""").fetchall():
    print(r)

con.close()