-- Staging model for Olist orders.
-- Keeps the latest version of each order (by source_lsn), drops logically deleted rows.
-- Note: customer_id is a foreign key to stg_customers.customer_id.

with source as (
    select * from {{ source('raw', 'raw_orders') }}
),

latest as (
    select
        *,
        row_number() over (
            partition by order_id
            order by source_lsn desc, kafka_offset desc
        ) as rn
    from source
)

select
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    order_approved_at,
    order_delivered_carrier_date,
    order_delivered_customer_date,
    order_estimated_delivery_date,
    source_ts,
    ingested_at,
    kafka_partition,
    kafka_offset
from latest
where rn = 1
  and op <> 'd'