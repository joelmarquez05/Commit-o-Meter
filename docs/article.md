# The Commit-o-Meter, reading how developers feel from public repositories

Most analytics on software projects count things. Commits per week, lines changed, issues closed, pull requests merged. These numbers tell you how much a team does. They say almost nothing about how the people doing the work actually feel. A repository can ship a lot of code while the maintainers slide into frustration and burnout, and the commit count alone will never show it.

The Commit-o-Meter is a small data pipeline that tries to read the second story. It takes the public text that developers leave behind, the commit messages, the issues, the pull requests and the discussion threads, and it adds a layer of meaning on top of the raw counts. It scores sentiment, it flags frustration, sarcasm and passive aggressive tone, and it folds those tone signals together with timing signals like night and weekend work to estimate a rough burnout risk per person per repo.

This article walks through the whole system end to end. The goal is to show a clean data engineering shape, not a single clever script, so the project is built the way a small production pipeline would be.

## The shape of the pipeline

The system follows a modern ELT pattern and then adds an enrichment phase that calls a language model. Each phase hands a clean table to the next one.

```text
[ GitHub API ]
      |
      v   phase 1, dlt ingestion
[ raw tables in DuckDB ]
      |
      v   phase 2, dbt staging
[ stg_communications, one common shape ]
      |
      +--> phase 3, batch model scoring --> [ scores ]
      |
      v   phase 4, dbt marts
[ star schema, fact and dimensions, burnout mart ]
      |
      v   phase 5, Evidence
[ interactive dashboard ]
```

The stack is deliberately light and runs on a laptop. dlt handles ingestion, dbt on DuckDB handles the transformation and the analytical marts, Gemini Flash handles the enrichment behind a provider agnostic interface, and Evidence builds the dashboard from markdown and SQL.

The repositories under study are a portfolio. core-js is the hero of the story because its maintainer has written openly about strain, and the others, redis, curl, vscode, kubernetes and actix web, are a comparison set of healthy and busy projects.

## Phase one, declarative ingestion with dlt

The first job is to pull data out of the GitHub API and land it without reshaping it. dlt is a good fit here because you declare what you want and it deals with pagination, schema inference and the load into DuckDB. The pipeline pulls five endpoints for every repo, the commits, the issues, the pull requests, the issue comments and the pull request comments, and writes them into a raw schema.

A single environment variable bounds how many pages the pipeline asks for, which keeps a test run fast and keeps the project inside the free side of the API. The raw tables keep the original field names from the API, so nothing is lost and the later steps can decide what matters.

## Phase two, staging with dbt

Raw API data is messy and every endpoint has a different shape. The staging layer turns each one into a small tidy model, and then a union model brings every text artifact into a single common shape. That union model, stg_communications, is the heart of the project.

Every row, whether it started life as a commit, an issue, a pull request or a comment, ends up with the same columns. A stable id, the repo, the event type, the author, the timestamp, the body text and the GitHub author association. One grain for every kind of message means the enrichment step and the analytics never have to care where a piece of text came from.

This is the moment where a pile of different API responses becomes one clean stream of developer communication.

## Phase three, the semantic enrichment layer

This is the part that makes the project more than a counter. Each message in stg_communications is sent to a language model that returns four signals.

* sentiment, a number from very negative to very positive where a plain technical note sits near zero
* frustration, a number from none to extreme
* is sarcastic, a flag for mocking tone
* is passive aggressive, a flag for messages that read polite on the surface but hostile underneath

The model is Gemini Flash on its free tier, and it is asked to return a strict JSON object so the output is always the same shape. The temperature is set to zero so the same message gets the same score on a rerun. The call sits behind a provider agnostic interface, so the model can be swapped for a local Ollama model or for DeepSeek later without touching the rest of the pipeline.

The scoring is incremental. The driver only scores messages that do not have a score yet, so a run can stop and start as the free tier rate limit allows, and it never pays twice for the same row.

A score is only useful if you can trust it, so the project validates the enrichment against ToxiCR, a public dataset of code review comments that humans labeled for toxicity. The validation maps the four affective signals into a single toxic guess, a message counts as toxic when it is passive aggressive or its frustration is high or its sentiment is very negative, and then it reports precision and recall against the human labels. That check turns the tone scores from a nice idea into something measured.

## Phase four, the star schema and the burnout model

With clean text and tone scores in hand, the data moves into a star schema that is easy to query and easy to explain.

* fact_communications has one row per message. It left joins the scores onto the staged messages, so every message is present even before it has been scored, and it carries a scored flag plus a set of derived fields. Among those derived fields is the project toxic rule, reused exactly from the validation step, and a few timing flags like hour of day, is night and is weekend.
* dim_repo, dim_author and dim_date are the dimensions. The author key folds the repo into the key, so the same login active in two repos becomes two author rows, which is what a per repo burnout view wants.
* mart_burnout_risk is where it comes together. It produces one risk score per author per repo by mixing timing signals with tone signals.

The burnout score is a weighted blend. Timing carries about four parts in ten through night share, weekend share and volume spikes, and tone carries about six parts in ten through mean frustration, negative sentiment, the toxic share and a falling sentiment trend. Every ratio is guarded so an author with no scored messages does not break the math, and the linguistic parts only count the messages that have a score. The weights are written out in plain SQL so they can be argued about, which is the point. A burnout score should be a transparent opinion, not a black box.

## Phase five, the dashboard

The last phase is an Evidence project that reads the marts straight from DuckDB. Evidence builds a fast static site from markdown pages with SQL queries inside them, which fits the rest of the local and file based stack.

There are four pages. An overview with the headline counts and the message mix by repo, a burnout page that ranks authors and shows the tier spread, a sentiment page for tone, and an activity page that plots the rhythm of work over time and the night and weekend share by repo. The activity and overview pages are complete from timing alone. The tone pages fill in as the enrichment run scores more messages.

## What the data says so far, and what it does not

It is worth being honest about the state of the run. The timing side of the pipeline is complete for every message, so the activity patterns and the volume comparisons are real today. The tone side depends on the model scoring, and on a free tier that scoring is slow, so only a small slice of messages carry a sentiment score at the time of writing. That means the burnout ranking is currently driven mostly by timing, and the sentiment panels are a preview rather than a verdict.

This is a feature of the design rather than a bug. The marts are built to be correct whether one percent or one hundred percent of the messages are scored, so the right move is to let the scoring catch up and then rebuild the marts with the same command. The interpretation changes as coverage grows, the structure does not.

## Limitations and honest notes

* The night and weekend windows use the UTC clock. GitHub timestamps are UTC and the pipeline does not convert them, so a developer in another timezone has shifted windows. This is a deliberate simplification.
* Partial score coverage skews the tone signals. Read the burnout tier next to the coverage column and treat low coverage scores as timing only.
* The same login in two repos becomes two author rows on purpose. A person level view across repos would need a separate identity model.
* Commits often carry no author association, so a commit only author can look like an outsider. Those messages fall into a clear unknown bucket.
* The sentiment trend needs at least two scored messages from an author before it means anything.

## What a maintainer could do with this

A view like this is not a verdict on any person. It is an early warning surface. A maintainer could watch for a repo where the weekend share climbs while sentiment drifts down, or for a contributor whose frustration rises across a release crunch, and start a kind conversation before things break. Counting commits will never start that conversation. Reading the words might.
