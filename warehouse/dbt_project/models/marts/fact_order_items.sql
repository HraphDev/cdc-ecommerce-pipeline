-- Fact table: one row per order item, with foreign keys to dimensions and basic measures.
-- The grain is the order line (order_id + order_item_id).

with order_items as (
    select * from {{ ref('stg_order_items') }}
),

orders as (
    select * from {{ ref('stg_orders') }}
),

final as (
    select
        -- Foreign Keys
        oi.order_id,
        oi.order_item_id,
        o.customer_id,
        oi.product_id,
        oi.seller_id,
        cast(o.order_purchase_timestamp as date) as date_day, -- FK vers dim_date
        
        -- Measures
        oi.price,
        oi.freight_value,
        (oi.price + oi.freight_value) as total_amount,
        oi.shipping_limit_date,
        o.order_status
    from order_items oi
    left join orders o
        on oi.order_id = o.order_id
)

select * from final