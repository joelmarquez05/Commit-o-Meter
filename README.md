# The Commit-o-Meter

This project reads public GitHub repositories and measures how the people who work on them feel. It looks at commit messages, pull requests, issues and discussion threads, and it tries to spot sentiment, sarcasm, passive aggressive tone, frustration and early signs of burnout.

The pipeline follows a modern ELT shape. First dlt ingests the raw data. Then dbt transforms it on top of DuckDB. After that a Python step calls a language model to add semantic scores. Finally the data lands in a star schema and an Evidence dashboard shows the results.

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

You need a GitHub token and a Google AI Studio key. Then install the Python dependencies.

```
pip install -r requirements.txt
```

## Status

This is a work in progress. The project scaffold is ready and the next step is the ingestion pipeline.
