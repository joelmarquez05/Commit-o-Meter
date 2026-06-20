---
title: Sentiment and tone
---

Every message now has a score, so these panels cover the whole dataset. Sentiment runs from minus one for very negative to plus one for very positive. Frustration runs from zero to one. Sarcasm and a polite but hostile tone are yes or no flags.

```sql coverage
select
    count(*) as n_scored,
    round(avg(sentiment), 3) as mean_sentiment,
    round(avg(frustration), 3) as mean_frustration,
    avg(case when is_sarcastic then 1.0 else 0 end) as sarcasm_share,
    avg(case when is_passive_aggressive then 1.0 else 0 end) as passive_aggressive_share
from commit_o_meter.fact
where is_scored
```

<BigValue data={coverage} value=n_scored title="Scored messages"/>
<BigValue data={coverage} value=mean_sentiment title="Mean sentiment"/>
<BigValue data={coverage} value=sarcasm_share title="Sarcasm" fmt=pct1/>
<BigValue data={coverage} value=passive_aggressive_share title="Passive aggressive" fmt=pct1/>

## Spread of sentiment

The healthy repos pile up just above zero. bun has a fat tail on the negative side.

```sql sentiment_rows
select
    sentiment,
    case when repo = 'oven-sh/bun' then 'bun' else 'healthy repos' end as group
from commit_o_meter.fact
where is_scored
```

<Histogram data={sentiment_rows} x=sentiment series=group title="Sentiment spread, bun against the rest"/>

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

## The most negative messages

Sorted by frustration first, then by how negative the sentiment is.

```sql most_negative
select
    repo,
    author,
    snippet,
    round(sentiment, 2) as sentiment,
    round(frustration, 2) as frustration
from commit_o_meter.comments
order by frustration desc, sentiment asc
limit 10
```

<DataTable data={most_negative} rows=10 wrapTitles=true/>

## Sarcasm and a polite but hostile tone

These are the two subtle signals the project cares about. The model flags them as yes or no, and most of the hits come from the bun protest threads.

```sql barbed
select
    repo,
    author,
    snippet,
    is_sarcastic,
    is_passive_aggressive,
    round(sentiment, 2) as sentiment
from commit_o_meter.comments
where is_sarcastic or is_passive_aggressive
order by is_passive_aggressive desc, is_sarcastic desc, sentiment asc
limit 10
```

<DataTable data={barbed} rows=10 wrapTitles=true/>
