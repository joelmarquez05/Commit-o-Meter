select
    b.*,
    a.repo,
    a.author,
    a.is_maintainer
from marts.mart_burnout_risk b
join marts.dim_author a using (author_key)
