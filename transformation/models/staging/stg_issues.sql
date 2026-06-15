-- real issues only. the issues endpoint also returns pull requests, so we
-- drop the rows that carry a pull_request url.
select
    'issue-' || cast(id as varchar) as communication_id,
    repo,
    'issue' as event_type,
    user__login as author,
    try_cast(created_at as timestamp) as created_at,
    trim(coalesce(title, '') || chr(10) || chr(10) || coalesce(body, '')) as body,
    author_association
from {{ source('raw', 'issues') }}
where pull_request__url is null
