-- grain, one communication. left join keeps every row even before it is scored. raw
-- measures from staging, score measures from the enrichment source, plus the temporal
-- flags the burnout mart needs and the project toxic rule. commits with no author fall
-- into an unknown bucket per repo so the author key is never null.
with comms as (
    select
        communication_id,
        repo,
        coalesce(author, 'unknown') as author,
        event_type,
        created_at,
        body_length,
        author_association
    from {{ ref('stg_communications') }}
),
scores as (
    select * from {{ source('scores', 'communication_scores') }}
)
select
    c.communication_id,

    md5(c.repo) as repo_key,
    md5(c.repo || '|' || c.author) as author_key,
    md5(cast(cast(c.created_at as date) as varchar)) as date_key,

    c.repo,
    c.author,
    c.event_type,
    c.author_association,
    c.created_at,

    c.body_length,

    s.sentiment,
    s.frustration,
    s.is_sarcastic,
    s.is_passive_aggressive,

    (s.communication_id is not null) as is_scored,

    -- project toxic rule, reused from enrichment/validate_toxicr.py. null when unscored so
    -- toxic rates are computed over scored rows only.
    case
        when s.communication_id is null then null
        else coalesce(s.is_passive_aggressive, false)
             or s.frustration >= 0.5
             or s.sentiment <= -0.4
    end as is_toxic,

    -- temporal derivations in utc, see the timezone note in the readme
    extract(hour from c.created_at) as hour_of_day,
    extract(hour from c.created_at) >= 22 or extract(hour from c.created_at) < 6 as is_night,
    extract(dow from c.created_at) in (0, 6) as is_weekend,
    cast(c.created_at as date) as created_date,
    cast(date_trunc('week', c.created_at) as date) as created_week
from comms c
left join scores s using (communication_id)
