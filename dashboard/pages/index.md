---
title: Commit o Meter
---

This dashboard reads public GitHub repositories and shows how the people who work on them sound. It blends when people work with how they write. Six repositories are the healthy comparison set. Two more, oven-sh/bun and organicmaps, are curated sets of hot threads and they play the dramatic cases, each with its own flavour of heat. Every message is scored by a language model for sentiment, frustration, sarcasm and a polite but hostile tone.

```sql kpis
select
    count(*) as n_comm,
    count(distinct repo) as n_repos,
    count(distinct author) as n_authors,
    sum(case when is_scored then 1 else 0 end) * 1.0 / count(*) as frac_scored
from commit_o_meter.fact
```

<BigValue data={kpis} value=n_comm title="Communications"/>
<BigValue data={kpis} value=n_repos title="Repositories"/>
<BigValue data={kpis} value=n_authors title="Authors"/>
<BigValue data={kpis} value=frac_scored title="Share scored" fmt=pct1/>

## How the repos sound

The healthy repos all sit in a narrow band of mildly positive sentiment. Two repos break it, organicmaps and bun, the only two with negative mean sentiment. organicmaps leans on a polite but hostile tone from a governance fight, bun leans on sarcasm from a protest against machine written code.

```sql tone_by_repo
select
    repo,
    round(avg(sentiment), 3) as mean_sentiment,
    round(avg(frustration), 3) as mean_frustration,
    round(avg(case when is_sarcastic then 1.0 else 0 end), 3) as sarcasm_share,
    round(avg(case when is_passive_aggressive then 1.0 else 0 end), 3) as passive_aggressive_share,
    count(*) as n
from commit_o_meter.fact
where is_scored
group by repo
order by mean_sentiment
```

<BarChart data={tone_by_repo} x=repo y=mean_sentiment title="Mean sentiment by repo, lower is darker" swapXY=true/>

<DataTable data={tone_by_repo} rows=7>
    <Column id=repo/>
    <Column id=mean_sentiment/>
    <Column id=mean_frustration/>
    <Column id=sarcasm_share fmt=pct1/>
    <Column id=passive_aggressive_share fmt=pct1/>
    <Column id=n/>
</DataTable>

## The bun drama, in their own words

These are real comments from the curated bun threads, the ones the model rated as most negative and frustrated. The text is trimmed to fit.

```sql bun_angry
select
    author,
    snippet,
    round(sentiment, 2) as sentiment,
    round(frustration, 2) as frustration
from commit_o_meter.comments
where repo = 'oven-sh/bun'
order by frustration desc, sentiment asc
limit 8
```

<DataTable data={bun_angry} rows=8 wrapTitles=true/>

And the same threads also run on sarcasm and a polite but hostile tone, which is the protest against machine written code.

```sql bun_sarcastic
select
    author,
    snippet,
    round(sentiment, 2) as sentiment,
    is_sarcastic,
    is_passive_aggressive
from commit_o_meter.comments
where repo = 'oven-sh/bun' and (is_sarcastic or is_passive_aggressive)
order by is_sarcastic desc, is_passive_aggressive desc
limit 8
```

<DataTable data={bun_sarcastic} rows=8 wrapTitles=true/>

## The organicmaps drama, in their own words

A different flavour of heat. This is a governance fight, so the tone is less sarcasm and more frustration and a polite but hostile push back.

```sql om_angry
select
    author,
    snippet,
    round(sentiment, 2) as sentiment,
    round(frustration, 2) as frustration,
    is_passive_aggressive
from commit_o_meter.comments
where repo = 'organicmaps/organicmaps'
order by frustration desc, sentiment asc
limit 8
```

<DataTable data={om_angry} rows=8 wrapTitles=true/>

## A calm repo for contrast

For comparison, here is how a healthy repo reads. The same model, very different tone.

```sql calm
select
    repo,
    author,
    snippet,
    round(sentiment, 2) as sentiment
from commit_o_meter.comments
where repo = 'redis/redis' and sentiment > 0.3
order by sentiment desc
limit 6
```

<DataTable data={calm} rows=6 wrapTitles=true/>

## Where to look next

* [Sentiment and tone](sentiment)
* [Burnout risk](burnout)
* [Activity over time](activity)
