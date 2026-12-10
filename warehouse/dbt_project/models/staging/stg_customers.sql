with source as (
    select * from {{ source('raw', 'raw_customers') }}
),

latest as (
    select
        *,
        row_number() over (
            partition by customer_id
            order by kafka_offset desc
        ) as rn
    from source
)

select
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix,
    customer_city,
    customer_state,
    source_ts,
    ingested_at,
    kafka_partition,
    kafka_offset
from latest
where rn = 1
  and op <> 'd'