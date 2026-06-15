-- one row per issue comment
select
    'issue_comment-' || cast(id as varchar) as communication_id,
    repo,
    'issue_comment' as event_type,
    user__login as author,
    try_cast(created_at as timestamp) as created_at,
    body,
    author_association
from {{ source('raw', 'issue_comments') }}
where body is not null
