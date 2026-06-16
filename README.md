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

The repositories are a portfolio. core-js is the hero of the story and redis, curl, vscode, kubernetes and actix web are the comparison set.

## Stack

* dlt for the ingestion
* dbt and DuckDB for the transformation and the analytical marts
* Gemini Flash for the semantic enrichment, behind a provider agnostic interface
* Evidence for the dashboard

## Setup

Copy the example environment file and add your own keys.

```
cp .env.example .env
```

You need a GitHub token and a Google AI Studio key. Then create a virtual environment and install the Python dependencies. On Windows the venv tools live under `.venv/Scripts`.

```
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

## Running the pipeline

Run every command from the project root. The DuckDB path in the dbt profile is relative to the root, so dbt has to be invoked from there.

### Phase 1, ingestion

Pull the five endpoints for every repo into the raw schema of the DuckDB file.

```
.venv/Scripts/python.exe ingestion/pipeline.py
```

Set `INGEST_MAX_PAGES` to bound how many pages each endpoint asks for, which keeps a test run small.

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

Set `ENRICH_LIMIT` to control how many new messages one run scores.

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

Phases 0 through 5 are built. Ingestion, staging, enrichment, the star schema and the dashboard all run. The remaining data step is the full enrichment, which scores most of the messages and is slow on the free tier. Run the enrichment again to add coverage, then rebuild the marts with the dbt build command above and the dashboard picks up the new scores.
