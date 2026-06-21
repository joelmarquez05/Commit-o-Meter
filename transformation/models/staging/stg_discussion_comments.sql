-- one row per discussion comment or reply
select
    'discussion_comment-' || cast(id as varchar) as communication_id,
    repo,
    'discussion_comment' as event_type,
    user__login as author,
    try_cast(created_at as timestamp) as created_at,
    body,
    author_association
from {{ source('raw', 'discussion_comments') }}
where body is not null
