-- one row per discussion, title and body joined as the text to score
select
    'discussion-' || cast(id as varchar) as communication_id,
    repo,
    'discussion' as event_type,
    user__login as author,
    try_cast(created_at as timestamp) as created_at,
    trim(coalesce(title, '') || chr(10) || chr(10) || coalesce(body, '')) as body,
    author_association
from {{ source('raw', 'discussions') }}
