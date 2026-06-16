-- a daily date spine from the first to the last communication. generate_series returns
-- timestamp in duckdb so each value is cast back to date. weekend is dow in (0,6) where
-- 0 is sunday.
with bounds as (
    select
        cast(min(created_at) as date) as min_date,
        cast(max(created_at) as date) as max_date
    from {{ ref('stg_communications') }}
),
spine as (
    select cast(unnest(generate_series(min_date, max_date, interval '1 day')) as date) as date_day
    from bounds
)
select
    date_day,
    md5(cast(date_day as varchar)) as date_key,
    extract(year from date_day) as year,
    extract(month from date_day) as month,
    extract(day from date_day) as day,
    extract(dow from date_day) as day_of_week,
    strftime(date_day, '%A') as day_name,
    extract(dow from date_day) in (0, 6) as is_weekend,
    extract(week from date_day) as iso_week,
    strftime(date_day, '%Y-%m') as year_month,
    cast(date_trunc('week', date_day) as date) as week_start_date
from spine
