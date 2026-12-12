-- Aggregated sales table, pre-computed for the dashboard.
-- This avoids Metabase having to scan the 112k rows of the fact table on every click.

with fact as (
    select * from {{ ref('fact_order_items') }}
),

dates as (
    select * from {{ ref('dim_date') }}
),

products as (
    select * from {{ ref('dim_product') }}
)

select
    d.year_month,
    p.product_category_name_english,
    count(distinct f.order_id) as total_orders,
    sum(f.price) as total_revenue,
    sum(f.freight_value) as total_freight,
    avg(f.price) as average_item_price
from fact f
left join dates d on f.date_day = d.date_day
left join products p on f.product_id = p.product_id
where f.order_status = 'delivered' -- On ne garde que les ventes validées
group by 1, 2