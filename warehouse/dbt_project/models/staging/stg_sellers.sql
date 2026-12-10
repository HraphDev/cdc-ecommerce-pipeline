-- Staging model for Olist sellers.
-- Keeps the latest version of each seller (by source_lsn), drops logically deleted rows.

with source as (
    select * from {{ source('raw', 'raw_sellers') }}
),

latest as (
    select
        *,
        row_number() over (
            partition by seller_id
            order by source_lsn desc, kafka_offset desc
        ) as rn
    from source
)

select
    seller_id,
    seller_zip_code_prefix,
    seller_city,
    seller_state,
    source_ts,
    ingested_at,
    kafka_partition,
    kafka_offset
from latest
where rn = 1
  and op <> 'd'