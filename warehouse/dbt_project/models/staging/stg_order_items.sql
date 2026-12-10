-- Staging model for Olist order items.
-- Keeps the latest version of each order_item (by source_lsn), drops logically deleted rows.

with source as (
    select * from {{ source('raw', 'raw_order_items') }}
),

latest as (
    select
        *,
        row_number() over (
            partition by order_id, order_item_id
            order by source_lsn desc, kafka_offset desc
        ) as rn
    from source
)

select
    order_id,
    order_item_id,
    product_id,
    seller_id,
    shipping_limit_date,
    price,
    freight_value,
    source_ts,
    ingested_at,
    kafka_partition,
    kafka_offset
from latest
where rn = 1
  and op <> 'd'