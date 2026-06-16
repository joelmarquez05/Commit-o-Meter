---
title: Sentiment and tone
---

These panels read only the messages that already have a score. Right now that is a tiny slice, so treat the shapes as a preview. After the full enrichment run they cover most of the messages.

```sql coverage
select
    sum(case when is_scored then 1 else 0 end) as n_scored,
    count(*) as n_total
from commit_o_meter.fact
```

<BigValue data={coverage} value=n_scored title="Scored messages"/>
<BigValue data={coverage} value=n_total title="Total messages"/>

```sql sentiment_rows
select
    sentiment,
    frustration,
    repo
from commit_o_meter.fact
where is_scored
```

<Histogram data={sentiment_rows} x=sentiment title="Sentiment spread"/>

```sql sentiment_by_repo
select
    repo,
    round(avg(sentiment), 3) as mean_sentiment,
    count(*) as n_scored
from commit_o_meter.fact
where is_scored
group by repo
order by mean_sentiment
```

<BarChart data={sentiment_by_repo} x=repo y=mean_sentiment title="Mean sentiment by repo" swapXY=true/>
