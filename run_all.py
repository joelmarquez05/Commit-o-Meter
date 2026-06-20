"""Run the whole pipeline end to end, in order.

Each phase runs as its own process, so a failure stops the chain with a clear
message about which step broke. This is just a convenience wrapper. Every step
can still be run on its own, see the README.

The scoring step honours ENRICH_LIMIT and ENRICH_PROVIDER from the environment.
On a fresh database raise ENRICH_LIMIT, or run the script again, until every
message has a score.

    python run_all.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable

# the dbt console script lives under Scripts on windows and bin elsewhere
DBT = ROOT / ".venv" / "Scripts" / "dbt.exe"
if not DBT.exists():
    DBT = ROOT / ".venv" / "bin" / "dbt"

DBT_BASE = [str(DBT), "build", "--project-dir", "transformation", "--profiles-dir", "transformation"]

STEPS = [
    ("ingest the healthy repos", [PY, "ingestion/pipeline.py"]),
    ("ingest the curated bun threads", [PY, "-m", "ingestion.bun_threads"]),
    ("build the staging layer", DBT_BASE + ["--select", "staging"]),
    ("score the new messages", [PY, "-m", "enrichment.classify"]),
    ("build the marts", DBT_BASE + ["--select", "marts+"]),
]


def run():
    for name, cmd in STEPS:
        print(f"\n=== {name} ===")
        result = subprocess.run(cmd, cwd=ROOT)
        if result.returncode != 0:
            print(f"step failed: {name}")
            sys.exit(result.returncode)
    print("\nall steps done. refresh the dashboard with npm run sources inside dashboard")


if __name__ == "__main__":
    run()
