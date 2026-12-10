import duckdb

con = duckdb.connect('data/warehouse.duckdb', read_only=True)
print('count:', con.execute('SELECT count(*) FROM stg_customers').fetchone()[0])
print('dup customer_id:', con.execute(
    'SELECT count(*) FROM (SELECT customer_id FROM stg_customers GROUP BY customer_id HAVING count(*) > 1)'
).fetchone()[0])
print('null customer_id:', con.execute(
    'SELECT count(*) FROM stg_customers WHERE customer_id IS NULL'
).fetchone()[0])
con.close()