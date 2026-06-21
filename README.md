# The Commit-o-Meter

This project reads public GitHub repositories and measures how the people who work on them feel. It looks at commit messages, pull requests, issues and discussion threads, and it tries to spot sentiment, sarcasm, passive aggressive tone, frustration and early signs of burnout.

Most analytics on a repo only count things like commits and merged pull requests. Those numbers tell you how much a team does. They say little about how the team feels. The Commit-o-Meter adds a layer of meaning on top of the counts, so a tired or frustrated project can stand out before the numbers alone would show it.

## How it works

The pipeline follows a modern ELT shape and then adds an enrichment phase that calls a language model. Each phase hands a clean table to the next one.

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

The repositories are a portfolio. Six of them, core-js, redis, curl, vscode, kubernetes and actix web, are healthy comparisons. Two are dramatic cases, pulled as a curated set of hot threads rather than in full. oven-sh/bun is heavy on sarcasm, a protest against machine written code. organicmaps is heavy on a polite but hostile tone, a governance fight between maintainers that lives in GitHub Discussions. They are the repos that break the calm band the others sit in.

## Stack

* dlt for the ingestion
* dbt and DuckDB for the transformation and the analytical marts
* a language model for the semantic enrichment, behind a provider agnostic interface. Gemini Flash and DeepSeek are both wired up, and you pick one with the `ENRICH_PROVIDER` variable
* Evidence for the dashboard

## Setup

Copy the example environment file and add your own keys.

```
cp .env.example .env
```

You need a GitHub token and a key for one model provider, either a Google AI Studio key for Gemini or a DeepSeek key. Then create a virtual environment and install the Python dependencies. On Windows the venv tools live under `.venv/Scripts`.

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

## Running the pipeline

Run every command from the project root. The DuckDB path in the dbt profile is relative to the root, so dbt has to be invoked from there.

To run the whole chain in one go, use the wrapper. It ingests, builds staging, scores and builds the marts in order, and stops with a clear message if a step fails. Refresh the dashboard after it finishes. The steps below explain each phase on its own.

```
.venv/Scripts/python.exe run_all.py
```

### Phase 1, ingestion

Pull the five endpoints for every healthy repo into the raw schema of the DuckDB file.

```
.venv/Scripts/python.exe ingestion/pipeline.py
```

Set `INGEST_MAX_PAGES` to bound how many pages each endpoint asks for, which keeps a test run small.

The two dramatic repos are loaded apart, only a curated set of threads, not the whole repo. Both loads are additive, so they leave the controls untouched and can be run again without making duplicates. bun comes from issues and pulls, organicmaps from GitHub Discussions over the GraphQL API.

```
.venv/Scripts/python.exe -m ingestion.bun_threads
.venv/Scripts/python.exe -m ingestion.organicmaps_threads
```

### Phase 2 and phase 4, dbt staging and marts

Build the staging views and the analytical marts and run the tests in one go.

```
.venv/Scripts/dbt.exe build --project-dir transformation --profiles-dir transformation
```

### Phase 3, enrichment

Score the staged messages with the language model. The run is incremental, so it only scores messages that do not have a score yet and you can run it again to continue.

```
.venv/Scripts/python.exe -m enrichment.classify
```

Set `ENRICH_LIMIT` to control how many new messages one run scores. Set `ENRICH_PROVIDER` to `gemini` or `deepseek` to choose the model behind the same interface.

### Quality check against ToxiCR

Measure how well the tone signals line up with a human labeled dataset of code review comments. It reports precision, recall, f1 and accuracy.

```
.venv/Scripts/python.exe -m enrichment.validate_toxicr
```

Set `VALIDATE_N` to control the sample size.

### Phase 5, the dashboard

The Evidence project reads the marts straight from DuckDB. Build the marts first, then start the dashboard.

```
cd dashboard
npm install
npm run sources
npm run dev
```

The dev server opens on a local port. Run dbt before Evidence and do not open the DuckDB file from both at the same instant.

## Data model

The warehouse has four schemas.

* raw, the untouched API tables loaded by dlt
* staging, tidy models per endpoint plus stg_communications, which unions every text artifact into one shape
* scores, the model output, one row per scored message
* marts, the star schema

The marts are a fact table and three dimensions. fact_communications has one row per message and left joins the scores, so every message is present even before it has been scored. dim_repo, dim_author and dim_date describe the repo, the person and the day. The author key folds the repo in, so the same login in two repos becomes two author rows.

mart_burnout_risk gives one risk score per author per repo. It blends timing signals like night and weekend share and volume spikes with tone signals like frustration, negative sentiment, the toxic share and a falling sentiment trend. The weights are written out in plain SQL so they are easy to read and easy to argue about.

## Status

Phases 0 through 5 are built and the enrichment is complete. Every message in the dataset is scored. Two repos stand out with negative mean sentiment, organicmaps and bun, each with its own flavour of heat, while the six controls sit in a calm positive band. organicmaps is the angriest on a polite but hostile tone, bun the most sarcastic. The remaining work is the write up.
