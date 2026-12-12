-- Date dimension: generated calendar covering the Olist order dates
-- and the dates used by the change simulator (current date).
-- We generate dates from 2016-01-01 to 2030-12-31.

with date_spine as (
    select
        cast(range as date) as date_day
    from range(
        date '2016-01-01',
        date '2030-12-31',
        interval 1 day
    )
)

select
    date_day,
    extract(year from date_day) as year,
    extract(month from date_day) as month,
    extract(day from date_day) as day,
    extract(quarter from date_day) as quarter,
    extract(dow from date_day) as day_of_week, -- 0 = Sunday
    strftime(date_day, '%Y-%m') as year_month
from date_spine