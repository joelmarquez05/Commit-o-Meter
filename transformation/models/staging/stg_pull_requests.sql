-- one row per pull request, title and body joined as the text to score
select
    'pr-' || cast(id as varchar) as communication_id,
    repo,
    'pull_request' as event_type,
    user__login as author,
    try_cast(created_at as timestamp) as created_at,
    trim(coalesce(title, '') || chr(10) || chr(10) || coalesce(body, '')) as body,
    author_association
from {{ source('raw', 'pull_requests') }}
