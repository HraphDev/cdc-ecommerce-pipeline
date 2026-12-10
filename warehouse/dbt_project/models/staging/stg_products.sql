-- Staging model for Olist products.
-- Keeps the latest version of each product (by source_lsn), drops logically deleted rows.
-- Note: column names keep the original Olist typos (lenght instead of length).

with source as (
    select * from {{ source('raw', 'raw_products') }}
),

latest as (
    select
        *,
        row_number() over (
            partition by product_id
            order by source_lsn desc, kafka_offset desc
        ) as rn
    from source
)

select
    product_id,
    product_category_name,
    product_name_lenght,
    product_description_lenght,
    product_photos_qty,
    product_weight_g,
    product_length_cm,
    product_height_cm,
    product_width_cm,
    source_ts,
    ingested_at,
    kafka_partition,
    kafka_offset
from latest
where rn = 1
  and op <> 'd'