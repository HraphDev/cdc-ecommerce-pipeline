import duckdb
con = duckdb.connect('data/warehouse.duckdb', read_only=True)
print("dim_product:", con.execute('SELECT count(*) FROM dim_product').fetchone()[0])
print("fact_order_items:", con.execute('SELECT count(*) FROM fact_order_items').fetchone()[0])
print("Total Revenue (for test):", con.execute('SELECT sum(total_amount) FROM fact_order_items').fetchone()[0])
con.close()