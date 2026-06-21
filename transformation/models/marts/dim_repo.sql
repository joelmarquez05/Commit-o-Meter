-- one row per repo. attributes are derived from the data only, no external lookups.
-- bun and organicmaps are the dramatic cases for the story, the other six are healthy comparisons.
with base as (
    select
        repo,
        count(*) as n_communications,
        count(distinct author) as n_authors,
        min(created_at) as first_seen_at,
        max(created_at) as last_seen_at,
        count(*) filter (where event_type = 'commit') as n_commits,
        count(*) filter (where event_type = 'issue') as n_issues,
        count(*) filter (where event_type = 'pull_request') as n_pull_requests,
        count(*) filter (where event_type in ('issue_comment', 'pr_comment')) as n_comments
    from {{ ref('stg_communications') }}
    group by repo
)
select
    md5(repo) as repo_key,
    repo,
    split_part(repo, '/', 1) as repo_owner,
    split_part(repo, '/', 2) as repo_name,
    repo in ('oven-sh/bun', 'organicmaps/organicmaps') as is_dramatic_repo,
    -- a transparent volume mix label, not a judgement. discussion heavy repos lean
    -- dramatic, commit heavy lean healthy. the real verdict comes from the burnout mart.
    case
        when n_comments * 1.0 / nullif(n_communications, 0) >= 0.5 then 'discussion heavy'
        else 'commit heavy'
    end as activity_profile,
    n_communications,
    n_authors,
    n_commits,
    n_issues,
    n_pull_requests,
    n_comments,
    first_seen_at,
    last_seen_at
from base
