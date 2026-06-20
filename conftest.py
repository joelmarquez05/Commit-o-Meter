import sys
from pathlib import Path

# put the project root on the path so the tests can import the enrichment package
sys.path.insert(0, str(Path(__file__).resolve().parent))
