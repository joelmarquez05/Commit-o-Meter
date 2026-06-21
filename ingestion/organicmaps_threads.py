"""Phase 1c, curated ingestion of a few hot discussions from organicmaps.

The organicmaps drama is a governance fight and it lives in GitHub Discussions,
a different endpoint from the issues and pulls the main pipeline reads. The
main repo is archived and read only, but the discussions are still readable
over the GraphQL API. We pull only a hand picked set of threads, the same idea
as the curated bun load, so the study gets a second dramatic repo with its own
signature, heavy on a polite but hostile tone rather than sarcasm.

The load is additive. It deletes any existing organicmaps rows from the two
discussion tables and appends the curated ones, so it can be run again without
making duplicates.

    python -m ingestion.organicmaps_threads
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

REPO = "organicmaps/organicmaps"
OWNER, NAME = REPO.split("/")

# curated governance discussions, verified 2026
DISCUSSION_NUMBERS = [9837, 8559, 6003]

QUERY = """
query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    discussion(number: $number) {
      databaseId title body createdAt authorAssociation
      author { login }
      comments(first: 100) {
        nodes {
          databaseId body createdAt authorAssociation
          author { login }
          replies(first: 100) {
            nodes { databaseId body createdAt authorAssociation author { login } }
          }
        }
      }
    }
  }
}
"""


def _graphql(number: int):
    body = json.dumps(
        {"query": QUERY, "variables": {"owner": OWNER, "name": NAME, "number": number}}
    ).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)["data"]["repository"]["discussion"]


def _node(raw, number=None):
    """Shape a discussion or comment node into the raw row the staging reads."""
    row = {
        "id": raw["databaseId"],
        "body": raw.get("body"),
        "created_at": raw.get("createdAt"),
        "author_association": raw.get("authorAssociation"),
        "user": {"login": (raw.get("author") or {}).get("login")},
        "repo": REPO,
    }
    if number is not None:
        row["discussion_number"] = number
    return row


def _clear_existing():
    con = duckdb.connect(str(DB_PATH))
    for table in ("discussions", "discussion_comments"):
        try:
            con.execute(f"delete from raw.{table} where repo = ?", [REPO])
        except duckdb.CatalogException:
            pass
    con.close()


@dlt.source(name="github")
def organicmaps_source():
    fetched = {n: _graphql(n) for n in DISCUSSION_NUMBERS}

    @dlt.resource(name="discussions", write_disposition="append")
    def discussions():
        for n, d in fetched.items():
            row = _node(d)
            row["title"] = d.get("title")
            yield row

    @dlt.resource(name="discussion_comments", write_disposition="append")
    def discussion_comments():
        for n, d in fetched.items():
            for c in d["comments"]["nodes"]:
                yield _node(c, number=n)
                for r in c["replies"]["nodes"]:
                    yield _node(r, number=n)

    return discussions, discussion_comments


def run():
    print(f"ingesting {len(DISCUSSION_NUMBERS)} curated {REPO} discussions")
    _clear_existing()
    pipeline = dlt.pipeline(
        pipeline_name="commit_o_meter",
        destination=dlt.destinations.duckdb(str(DB_PATH)),
        dataset_name="raw",
    )
    info = pipeline.run(organicmaps_source())
    print(info)


if __name__ == "__main__":
    run()
