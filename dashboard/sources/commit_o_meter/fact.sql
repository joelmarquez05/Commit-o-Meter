select
    repo,
    author,
    event_type,
    created_at,
    body_length,
    is_scored,
    is_toxic,
    sentiment,
    frustration,
    is_sarcastic,
    is_passive_aggressive,
    hour_of_day,
    is_night,
    is_weekend
from marts.fact_communications
