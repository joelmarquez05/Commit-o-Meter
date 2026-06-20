"""Phase 1b, curated ingestion of a few hot threads from oven-sh/bun.

The main pipeline pulls recent activity across a whole repo. bun is different.
We do not want the whole repo, only a hand picked set of threads that carry
real heat, so the dramatic side of the study has a repo that breaks the flat
sentiment range of the healthy controls. The threads were verified in 2026.

The load is additive. It deletes any existing bun rows from the raw tables and
appends the curated ones, so the six control repos are never touched and the
script can be run again without making duplicates.

    python -m ingestion.bun_threads
"""

import json
import os
import urllib.request
from pathlib import Path

import dlt
import duckdb
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "commit_o_meter.duckdb"

REPO = "oven-sh/bun"

# curated drama threads, verified 2026. issues and pull requests kept apart so
# each body lands in the right raw table, since staging drops pull requests
# from the issues stream.
ISSUE_NUMBERS = [27664, 28583, 30326, 30897, 27779, 30766]
PR_NUMBERS = [30702, 30706, 30680, 30412]

# bound the conversation so one large thread does not dominate the sample
MAX_COMMENTS = int(os.getenv("BUN_MAX_COMMENTS", "80"))

HEADERS = {
    "Accept": "application/vnd.github+json",
}


def _auth_headers():
    return {**HEADERS, "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"}


def _get_one(path: str):
    req = urllib.request.Request(f"https://api.github.com{path}", headers=_auth_headers())
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def _get_all(path: str, cap: int):
    """Follow the Link header until we run out or hit the cap."""
    rows = []
    sep = "&" if "?" in path else "?"
    url = f"https://api.github.com{path}{sep}per_page=100"
    while url and len(rows) < cap:
        req = urllib.request.Request(url, headers=_auth_headers())
        with urllib.request.urlopen(req) as resp:
            rows.extend(json.load(resp))
            url = _next_link(resp.headers.get("Link"))
    return rows[:cap]


def _next_link(link_header: str | None):
    if not link_header:
        return None
    for part in link_header.split(","):
        section = part.split(";")
        if len(section) >= 2 and 'rel="next"' in section[1]:
            return section[0].strip().strip("<>")
    return None


def _clear_existing():
    """Drop any earlier bun rows so the append stays idempotent."""
    con = duckdb.connect(str(DB_PATH))
    for table in ("issues", "issue_comments", "pull_requests", "pr_comments"):
        try:
            con.execute(f"delete from raw.{table} where repo = ?", [REPO])
        except duckdb.CatalogException:
            pass  # table not created yet
    con.close()


@dlt.source(name="github")
def bun_source():
    @dlt.resource(name="issues", write_disposition="append")
    def issues():
        for n in ISSUE_NUMBERS:
            yield dict(_get_one(f"/repos/{REPO}/issues/{n}"), repo=REPO)

    @dlt.resource(name="pull_requests", write_disposition="append")
    def pull_requests():
        for n in PR_NUMBERS:
            yield dict(_get_one(f"/repos/{REPO}/pulls/{n}"), repo=REPO)

    @dlt.resource(name="issue_comments", write_disposition="append")
    def issue_comments():
        for n in ISSUE_NUMBERS + PR_NUMBERS:
            for row in _get_all(f"/repos/{REPO}/issues/{n}/comments", MAX_COMMENTS):
                yield dict(row, repo=REPO)

    @dlt.resource(name="pr_comments", write_disposition="append")
    def pr_comments():
        for n in PR_NUMBERS:
            for row in _get_all(f"/repos/{REPO}/pulls/{n}/comments", MAX_COMMENTS):
                yield dict(row, repo=REPO)

    return issues, pull_requests, issue_comments, pr_comments


def run():
    n_threads = len(ISSUE_NUMBERS) + len(PR_NUMBERS)
    print(f"ingesting {n_threads} curated {REPO} threads, up to {MAX_COMMENTS} comments each")
    _clear_existing()
    pipeline = dlt.pipeline(
        pipeline_name="commit_o_meter",
        destination=dlt.destinations.duckdb(str(DB_PATH)),
        dataset_name="raw",
    )
    info = pipeline.run(bun_source())
    print(info)


if __name__ == "__main__":
    run()
