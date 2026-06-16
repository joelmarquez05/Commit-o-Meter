---
title: Commit o Meter
---

This dashboard reads public GitHub repositories and shows how the people who work on them sound. It blends when people work with how they write. core-js is the hero repo and the others are the comparison set.

```sql kpis
select
    count(*) as n_comm,
    count(distinct repo) as n_repos,
    count(distinct author) as n_authors,
    sum(case when is_scored then 1 else 0 end) as n_scored,
    sum(case when is_scored then 1 else 0 end) * 1.0 / count(*) as frac_scored
from commit_o_meter.fact
```

<BigValue data={kpis} value=n_comm title="Communications"/>
<BigValue data={kpis} value=n_repos title="Repositories"/>
<BigValue data={kpis} value=n_authors title="Authors"/>
<BigValue data={kpis} value=frac_scored title="Share scored" fmt=pct1/>

The sentiment and tone panels stay thin until the full enrichment run scores most of the messages. Everything about timing is already complete.

```sql by_repo
select
    repo,
    count(*) as n_comm
from commit_o_meter.fact
group by repo
order by n_comm desc
```

<BarChart data={by_repo} x=repo y=n_comm title="Communications by repo" swapXY=true/>

## Where to look next

* [Burnout risk](burnout)
* [Sentiment and tone](sentiment)
* [Activity over time](activity)
