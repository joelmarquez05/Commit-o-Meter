-- one row per author within a repo. the surrogate key folds repo in so the same github
-- login active in two repos becomes two rows, which is what the burnout analysis wants and
-- it dodges the cross repo same login collision seen in the data. some commits have no
-- author at all, those collapse into an unknown bucket per repo so the key is never null.
with comms as (
    select
        repo,
        coalesce(author, 'unknown') as author,
        created_at,
        event_type,
        author_association
    from {{ ref('stg_communications') }}
),
per_author as (
    select
        repo,
        author,
        count(*) as n_communications,
        min(created_at) as first_seen_at,
        max(created_at) as last_seen_at,
        count(*) filter (where event_type = 'commit') as n_commits,
        -- commits carry a null association so we ignore nulls. mode picks the most
        -- frequent non null value.
        mode(author_association) as dominant_author_association,
        count(*) filter (where author_association is null) as n_null_association
    from comms
    group by repo, author
)
select
    md5(repo || '|' || author) as author_key,
    md5(repo) as repo_key,
    repo,
    author,
    coalesce(dominant_author_association, 'UNKNOWN') as dominant_author_association,
    coalesce(dominant_author_association, 'UNKNOWN') in ('OWNER', 'MEMBER', 'COLLABORATOR') as is_maintainer,
    n_communications,
    n_commits,
    n_null_association,
    first_seen_at,
    last_seen_at
from per_author
