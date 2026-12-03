-- Loads the Olist CSV files into the source database.
-- Tables are loaded in foreign-key order. Safe to re-run (it empties the tables first).
\set ON_ERROR_STOP on

TRUNCATE order_items, orders, products, sellers, customers;

COPY customers   FROM '/data/olist_customers_dataset.csv'   WITH (FORMAT csv, HEADER true);
COPY products    FROM '/data/olist_products_dataset.csv'    WITH (FORMAT csv, HEADER true);
COPY sellers     FROM '/data/olist_sellers_dataset.csv'     WITH (FORMAT csv, HEADER true);
COPY orders      FROM '/data/olist_orders_dataset.csv'      WITH (FORMAT csv, HEADER true);
COPY order_items FROM '/data/olist_order_items_dataset.csv' WITH (FORMAT csv, HEADER true);