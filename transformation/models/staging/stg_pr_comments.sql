-- one row per pull request review comment
select
    'pr_comment-' || cast(id as varchar) as communication_id,
    repo,
    'pr_comment' as event_type,
    user__login as author,
    try_cast(created_at as timestamp) as created_at,
    body,
    author_association
from {{ source('raw', 'pr_comments') }}
where body is not null
