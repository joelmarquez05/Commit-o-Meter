"""Quality check for the enrichment layer.

Runs the same classifier we use in production against the ToxiCR dataset of
labeled code review comments and reports how well our affective signals line
up with human labeled toxicity. We map our scores to a single toxic guess and
compare it with the ground truth. The dataset is downloaded on demand and
kept in data, which is gitignored, so we never redistribute it.

Run from the project root with:
    python -m enrichment.validate_toxicr
"""

import os
import urllib.request
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from enrichment.providers.gemini import GeminiProvider

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "toxicr.xlsx"
URL = "https://raw.githubusercontent.com/WSU-SEAL/ToxiCR/master/models/code-review-dataset-full.xlsx"

N = int(os.getenv("VALIDATE_N", "100"))
SEED = int(os.getenv("VALIDATE_SEED", "42"))
FRUSTRATION_T = float(os.getenv("TOXIC_FRUSTRATION", "0.5"))
SENTIMENT_T = float(os.getenv("TOXIC_SENTIMENT", "-0.4"))


def _ensure_dataset():
    DATA.parent.mkdir(parents=True, exist_ok=True)
    if not DATA.exists():
        print("downloading ToxiCR dataset...")
        urllib.request.urlretrieve(URL, DATA)


def _is_toxic(scores) -> bool:
    # map our affective signals to a single toxic guess
    return (
        scores.is_passive_aggressive
        or scores.frustration >= FRUSTRATION_T
        or scores.sentiment <= SENTIMENT_T
    )


def _balanced_sample(df: pd.DataFrame) -> pd.DataFrame:
    # half toxic and half clean so recall is measured fairly
    half = N // 2
    toxic = df[df.is_toxic == 1].sample(min(half, int((df.is_toxic == 1).sum())), random_state=SEED)
    clean = df[df.is_toxic == 0].sample(min(N - len(toxic), int((df.is_toxic == 0).sum())), random_state=SEED)
    return pd.concat([toxic, clean]).sample(frac=1, random_state=SEED).reset_index(drop=True)


def run():
    _ensure_dataset()
    df = pd.read_excel(DATA)
    sample = _balanced_sample(df)
    provider = GeminiProvider()
    print(f"validating on {len(sample)} comments with {provider.name} {provider.model}")

    tp = fp = tn = fn = 0
    for msg, truth in zip(sample.message, sample.is_toxic):
        try:
            scores = provider.classify(str(msg)[:6000])
        except Exception as e:
            print(f"  skip: {e}")
            continue
        pred = _is_toxic(scores)
        if pred and truth == 1:
            tp += 1
        elif pred and truth == 0:
            fp += 1
        elif not pred and truth == 0:
            tn += 1
        else:
            fn += 1

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    total = tp + fp + tn + fn
    accuracy = (tp + tn) / total if total else 0.0

    print(f"confusion  tp={tp} fp={fp} tn={tn} fn={fn}")
    print(f"precision  {precision:.2f}")
    print(f"recall     {recall:.2f}")
    print(f"f1         {f1:.2f}")
    print(f"accuracy   {accuracy:.2f}")


if __name__ == "__main__":
    run()
