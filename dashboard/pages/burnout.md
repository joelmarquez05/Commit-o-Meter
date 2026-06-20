---
title: Burnout risk
---

Burnout risk is one score per author per repo. It mixes timing signals like night and weekend share and volume spikes with tone signals like frustration and a falling sentiment trend. Timing weighs about four in ten and tone about six in ten. Read the tier next to the coverage column, because tone only counts the messages that already have a score.

The ranking keeps authors with at least five messages so a single late night note does not float to the top.

```sql top_burnout
select
    author,
    repo,
    burnout_risk_score,
    burnout_tier,
    n_total,
    round(night_share, 3) as night_share,
    round(weekend_share, 3) as weekend_share,
    round(mean_frustration, 3) as mean_frustration,
    scored_coverage
from commit_o_meter.burnout
where meets_min_sample
order by burnout_risk_score desc
limit 25
```

<DataTable data={top_burnout} rows=15/>

```sql tier_counts
select
    burnout_tier,
    count(*) as n_authors
from commit_o_meter.burnout
where meets_min_sample
group by burnout_tier
order by case burnout_tier when 'low' then 1 when 'medium' then 2 else 3 end
```

<BarChart data={tier_counts} x=burnout_tier y=n_authors title="Authors by burnout tier"/>

The scatter below puts timing against tone. Calm work sits in the bottom left. The frustrated bun authors pull up and to the right.

```sql risk_scatter
select
    repo,
    night_share,
    mean_frustration,
    burnout_risk_score
from commit_o_meter.burnout
where meets_min_sample and mean_frustration is not null
```

<ScatterPlot data={risk_scatter} x=night_share y=mean_frustration series=repo title="Night share against frustration"/>

## What the heat sounds like

The author at the top of the ranking is not an abstract score. These are their own messages, the frustrated ones that drove the tier up.

```sql top_author_comments
select
    author,
    snippet,
    round(sentiment, 2) as sentiment,
    round(frustration, 2) as frustration
from commit_o_meter.comments
where author = (
    select author from commit_o_meter.burnout
    where meets_min_sample and mean_frustration is not null
    order by burnout_risk_score desc
    limit 1
)
order by frustration desc
limit 6
```

<DataTable data={top_author_comments} rows=6 wrapTitles=true/>
