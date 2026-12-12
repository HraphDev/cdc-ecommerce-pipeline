-- Static reference table: product category name translation (PT -> EN).
-- Loaded directly from CSV with read_csv_auto (no CDC: it is a reference table).
-- The CSV has a UTF-8 BOM; DuckDB handles it natively.

{{ config(materialized='table') }}

select
    product_category_name,
    product_category_name_english
from read_csv_auto(
    '../../data/olist_product_category_name_translation.csv',
    header = true,
    delim = ','
)