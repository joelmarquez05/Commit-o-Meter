"""Phase 3, batch semantic enrichment.

Reads the staged communications, asks a language model to rate each one, and
writes the scores back to DuckDB in the scores schema. The run is incremental,
it only scores rows that do not have a score yet, so you can run it again to
continue where you stopped. This matters with the free tier rate limits.

Run from the project root with:
    python -m enrichment.classify
"""

import os
import time
from pathlib import Path

import duckdb
from dotenv import load_dotenv

from enrichment.providers.gemini import GeminiProvider

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "commit_o_meter.duckdb"

# how many new messages to score in one run, and an optional pause between
# calls to stay under the free tier rate limit
LIMIT = int(os.getenv("ENRICH_LIMIT", "100"))
SLEEP = float(os.getenv("ENRICH_SLEEP", "0"))
MAX_CHARS = 6000

CREATE = """
create schema if not exists scores;
create table if not exists scores.communication_scores (
    communication_id varchar primary key,
    sentiment double,
    frustration double,
    is_sarcastic boolean,
    is_passive_aggressive boolean,
    provider varchar,
    model varchar
);
"""

SELECT_TODO = """
select c.communication_id, c.body
from staging.stg_communications c
left join scores.communication_scores s using (communication_id)
where s.communication_id is null
limit ?
"""


def _classify_with_retry(provider, text, attempts=2):
    for i in range(attempts):
        try:
            return provider.classify(text)
        except Exception as e:
            if i + 1 == attempts:
                print(f"  skip after {attempts} tries: {e}")
                return None
            time.sleep(3)


def run():
    provider = GeminiProvider()
    con = duckdb.connect(str(DB_PATH))
    con.execute(CREATE)
    todo = con.execute(SELECT_TODO, [LIMIT]).fetchall()
    print(f"scoring {len(todo)} communications with {provider.name} {provider.model}")

    done = 0
    for cid, body in todo:
        scores = _classify_with_retry(provider, body[:MAX_CHARS])
        if scores is None:
            continue
        con.execute(
            "insert or replace into scores.communication_scores values (?,?,?,?,?,?,?)",
            [
                cid,
                scores.sentiment,
                scores.frustration,
                scores.is_sarcastic,
                scores.is_passive_aggressive,
                provider.name,
                provider.model,
            ],
        )
        done += 1
        if SLEEP:
            time.sleep(SLEEP)

    total = con.execute("select count(*) from scores.communication_scores").fetchone()[0]
    con.close()
    print(f"scored {done} new communications, {total} scored in total")


if __name__ == "__main__":
    run()
