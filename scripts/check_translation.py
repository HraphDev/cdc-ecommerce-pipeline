import duckdb

con = duckdb.connect('data/warehouse.duckdb', read_only=True)

print('count:', con.execute('SELECT count(*) FROM stg_product_category_translation').fetchone()[0])
print('columns:', [d[0] for d in con.execute('DESCRIBE stg_product_category_translation').fetchall()])
print('first 3 rows:')
for r in con.execute('SELECT * FROM stg_product_category_translation LIMIT 3').fetchall():
    print('  ', r)

con.close()