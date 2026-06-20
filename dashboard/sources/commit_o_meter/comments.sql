-- real message text joined with its tone scores, so the pages can show
-- concrete examples and not just averages. the body is cleaned of line breaks
-- and trimmed so it fits in a table cell.
select
    c.repo,
    c.author,
    c.event_type,
    c.created_at,
    left(regexp_replace(trim(c.body), '\s+', ' ', 'g'), 240) as snippet,
    c.body_length,
    s.sentiment,
    s.frustration,
    s.is_sarcastic,
    s.is_passive_aggressive
from staging.stg_communications c
join scores.communication_scores s using (communication_id)
where c.body_length >= 20
