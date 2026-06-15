"""Gemini Flash provider, free tier friendly.

Uses structured output so the model returns exactly the score schema we
defined, with no parsing guesswork.
"""

import os
import time
from pathlib import Path

from google import genai
from google.genai import types

from .base import CommunicationScores, Provider

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "classify_system.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

TRANSIENT = ("429", "503", "unavailable", "resource_exhausted", "overloaded", "deadline")


def _is_transient(error: Exception) -> bool:
    text = str(error).lower()
    return any(token in text for token in TRANSIENT)


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, model: str | None = None, max_retries: int = 4):
        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        self.max_retries = max_retries

    def classify(self, text: str) -> CommunicationScores:
        for attempt in range(self.max_retries):
            try:
                resp = self.client.models.generate_content(
                    model=self.model,
                    contents=text,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        response_mime_type="application/json",
                        response_schema=CommunicationScores,
                        temperature=0,
                    ),
                )
                if isinstance(resp.parsed, CommunicationScores):
                    return resp.parsed
                # fall back to parsing the raw json text if the sdk did not parse it
                return CommunicationScores.model_validate_json(resp.text)
            except Exception as error:
                # retry transient overloads and rate limits, give up on the rest
                if not _is_transient(error) or attempt + 1 == self.max_retries:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError("unreachable")
