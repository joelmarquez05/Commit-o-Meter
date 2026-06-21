-- every textual artifact in one common shape. this is the table the
-- enrichment layer reads and the grain of the fact table.
with unioned as (
    select * from {{ ref('stg_commits') }}
    union all
    select * from {{ ref('stg_issues') }}
    union all
    select * from {{ ref('stg_issue_comments') }}
    union all
    select * from {{ ref('stg_pull_requests') }}
    union all
    select * from {{ ref('stg_pr_comments') }}
    union all
    select * from {{ ref('stg_discussions') }}
    union all
    select * from {{ ref('stg_discussion_comments') }}
)
select
    communication_id,
    repo,
    event_type,
    author,
    created_at,
    body,
    author_association,
    length(body) as body_length
from unioned
where body is not null and trim(body) <> ''
