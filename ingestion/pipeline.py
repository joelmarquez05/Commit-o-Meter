"""Phase 1, declarative ingestion.

Pulls commit messages, issues, pull requests and their comments from the
GitHub API and loads them into the raw schema of a local DuckDB file. dlt
takes care of pagination state, schema inference and the load itself, so we
only describe what we want.
"""

import os
from pathlib import Path

import dlt
from dlt.sources.helpers.rest_client import RESTClient
from dlt.sources.helpers.rest_client.auth import BearerTokenAuth
from dlt.sources.helpers.rest_client.paginators import HeaderLinkPaginator
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "commit_o_meter.duckdb"

# repos we study. healthy controls together with well known drama and
# burnout cases, plus one hero repo (core-js) for the narrative.
REPOS = [
    "zloirock/core-js",
    "actix/actix-web",
    "redis/redis",
    "curl/curl",
    "microsoft/vscode",
    "kubernetes/kubernetes",
]

# how many pages of 100 items to pull per endpoint per repo. this keeps us
# inside the github rate limit and bounds the article scope. raise the env
# var for a deeper run. the cap is printed so we never pretend full coverage.
MAX_PAGES = int(os.getenv("INGEST_MAX_PAGES", "5"))


def github_client() -> RESTClient:
    token = os.environ["GITHUB_TOKEN"]
    return RESTClient(
        base_url="https://api.github.com",
        auth=BearerTokenAuth(token),
        paginator=HeaderLinkPaginator(),
        headers={"Accept": "application/vnd.github+json"},
    )


def _pages(client: RESTClient, path: str, params: dict | None = None):
    """Yield up to MAX_PAGES pages, tagging nothing here, just bounding volume."""
    params = {"per_page": 100, **(params or {})}
    for i, page in enumerate(client.paginate(path, params=params)):
        yield page
        if i + 1 >= MAX_PAGES:
            break


@dlt.source(name="github")
def github_source():
    client = github_client()

    def _collect(path: str, params: dict | None = None):
        for repo in REPOS:
            for page in _pages(client, path.format(repo=repo), params):
                # carry the repo on every row so the marts can split by repo
                yield [dict(row, repo=repo) for row in page]

    @dlt.resource(name="commits", write_disposition="replace")
    def commits():
        yield from _collect("/repos/{repo}/commits")

    @dlt.resource(name="issues", write_disposition="replace")
    def issues():
        yield from _collect("/repos/{repo}/issues", {"state": "all"})

    @dlt.resource(name="issue_comments", write_disposition="replace")
    def issue_comments():
        yield from _collect("/repos/{repo}/issues/comments")

    @dlt.resource(name="pull_requests", write_disposition="replace")
    def pull_requests():
        yield from _collect("/repos/{repo}/pulls", {"state": "all"})

    @dlt.resource(name="pr_comments", write_disposition="replace")
    def pr_comments():
        yield from _collect("/repos/{repo}/pulls/comments")

    return commits, issues, issue_comments, pull_requests, pr_comments


def run():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"ingesting {len(REPOS)} repos, up to {MAX_PAGES} pages per endpoint")
    pipeline = dlt.pipeline(
        pipeline_name="commit_o_meter",
        destination=dlt.destinations.duckdb(str(DB_PATH)),
        dataset_name="raw",
    )
    info = pipeline.run(github_source())
    print(info)


if __name__ == "__main__":
    run()
