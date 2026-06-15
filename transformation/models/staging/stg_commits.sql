-- one row per commit, normalized for the semantic layer
select
    'commit-' || sha as communication_id,
    repo,
    'commit' as event_type,
    coalesce(author__login, commit__author__name) as author,
    try_cast(commit__author__date as timestamp) as created_at,
    commit__message as body,
    cast(null as varchar) as author_association
from {{ source('raw', 'commits') }}
where commit__message is not null
