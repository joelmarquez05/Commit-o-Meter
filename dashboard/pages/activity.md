---
title: Activity over time
---

This page is about timing, so it does not need any scores. It is complete today. core-js is the hero repo and you can compare its rhythm with the others. The night and weekend windows use the UTC clock, which is a simplification worth keeping in mind.

```sql by_week
select
    date_trunc('week', created_at) as week,
    repo,
    count(*) as n_comm
from commit_o_meter.fact
where created_at >= (select max(created_at) from commit_o_meter.fact) - interval '2 years'
group by week, repo
order by week
```

<LineChart data={by_week} x=week y=n_comm series=repo title="Communications per week"/>

```sql temporal_by_repo
select
    repo,
    round(avg(case when is_night then 1.0 else 0 end), 3) as night_share,
    round(avg(case when is_weekend then 1.0 else 0 end), 3) as weekend_share
from commit_o_meter.fact
group by repo
order by night_share desc
```

<BarChart data={temporal_by_repo} x=repo y=night_share title="Night share by repo" swapXY=true/>

<DataTable data={temporal_by_repo}/>
