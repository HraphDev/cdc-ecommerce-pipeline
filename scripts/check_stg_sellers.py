import duckdb
con = duckdb.connect('data/warehouse.duckdb', read_only=True)
print('count:', con.execute('SELECT count(*) FROM stg_sellers').fetchone()[0])
print('dup seller_id:', con.execute(
    'SELECT count(*) FROM (SELECT seller_id FROM stg_sellers GROUP BY seller_id HAVING count(*) > 1)'
).fetchone()[0])
con.close()