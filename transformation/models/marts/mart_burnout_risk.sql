-- burnout risk per author per repo from temporal and linguistic signals. weights are
-- explicit so the article can defend them. temporal weight 0.40, linguistic weight 0.60.
with f as (
    select * from {{ ref('fact_communications') }}
),
weekly as (
    select repo_key, author_key, created_week, count(*) as n_week
    from f
    group by repo_key, author_key, created_week
),
weekly_stats as (
    select
        repo_key, author_key,
        avg(n_week) as mean_week,
        stddev_samp(n_week) as sd_week,
        max(n_week) as max_week,
        count(*) as active_weeks
    from weekly
    group by repo_key, author_key
),
temporal as (
    select
        repo_key, author_key,
        count(*) as n_total,
        count(*) filter (where is_night) * 1.0 / nullif(count(*), 0) as night_share,
        count(*) filter (where is_weekend) * 1.0 / nullif(count(*), 0) as weekend_share
    from f
    group by repo_key, author_key
),
linguistic as (
    select
        repo_key, author_key,
        count(*) filter (where is_scored) as n_scored,
        avg(sentiment) filter (where is_scored) as mean_sentiment,
        avg(frustration) filter (where is_scored) as mean_frustration,
        -- avg(bool) is not allowed in this duckdb build, so cast to int for boolean rates
        avg(cast(is_toxic as int)) filter (where is_scored) as toxic_rate,
        avg(cast(is_passive_aggressive as int)) filter (where is_scored) as passive_aggressive_rate,
        -- sentiment trend, slope over time in seconds. regr_slope is nan with one point so
        -- require two scored rows and neutralise nan with isfinite.
        case
            when count(*) filter (where is_scored) >= 2
                 and isfinite(regr_slope(sentiment, epoch(created_at)))
            then regr_slope(sentiment, epoch(created_at))
            else null
        end as sentiment_slope_per_sec
    from f
    group by repo_key, author_key
),
combined as (
    select
        t.repo_key, t.author_key, t.n_total,
        coalesce(l.n_scored, 0) as n_scored,
        coalesce(l.n_scored, 0) * 1.0 / nullif(t.n_total, 0) as scored_coverage,
        t.night_share, t.weekend_share,
        case
            when ws.sd_week is null or ws.sd_week = 0 then 0.0
            else least(greatest((ws.max_week - ws.mean_week) / nullif(ws.sd_week, 0), 0.0), 4.0) / 4.0
        end as volume_spike_score,
        l.mean_sentiment, l.mean_frustration, l.toxic_rate, l.passive_aggressive_rate,
        l.sentiment_slope_per_sec,
        case
            when l.sentiment_slope_per_sec is null then 0.0
            else least(greatest(-l.sentiment_slope_per_sec * 86400.0 * 30.0, 0.0), 1.0)
        end as sentiment_decline_score
    from temporal t
    left join weekly_stats ws using (repo_key, author_key)
    left join linguistic l using (repo_key, author_key)
),
components as (
    select
        *,
        coalesce(night_share, 0.0) as c_night,
        coalesce(weekend_share, 0.0) as c_weekend,
        coalesce(volume_spike_score, 0.0) as c_spike,
        coalesce(mean_frustration, 0.0) as c_frustration,
        coalesce(greatest(-mean_sentiment, 0.0), 0.0) as c_negativity,
        coalesce(toxic_rate, 0.0) as c_toxic,
        coalesce(sentiment_decline_score, 0.0) as c_decline
    from combined
),
weighted as (
    select
        *,
        0.15 * c_night + 0.10 * c_weekend + 0.15 * c_spike
      + 0.20 * c_frustration + 0.15 * c_negativity + 0.15 * c_toxic + 0.10 * c_decline as risk_unit
    from components
)
select
    repo_key,
    author_key,
    n_total,
    n_scored,
    scored_coverage,
    -- the ranking should ignore authors with too few messages, one late note
    -- must not float to the top. the rule lives here, not in each dashboard query.
    n_total >= 5 as meets_min_sample,
    night_share,
    weekend_share,
    volume_spike_score,
    mean_sentiment,
    mean_frustration,
    toxic_rate,
    passive_aggressive_rate,
    sentiment_slope_per_sec,
    round(100.0 * risk_unit, 1) as burnout_risk_score,
    case
        when 100.0 * risk_unit >= 60 then 'high'
        when 100.0 * risk_unit >= 30 then 'medium'
        else 'low'
    end as burnout_tier
from weighted
