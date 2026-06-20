"""DeepSeek provider, faster than the Gemini free tier and no daily cap.

DeepSeek exposes an API that is compatible with the OpenAI client, so we point
the OpenAI client at the DeepSeek base url. The model returns JSON, which we
validate against the same score schema every provider shares.
"""

import os
import time
from pathlib import Path

from openai import OpenAI

from .base import CommunicationScores, Provider

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "classify_system.txt"
SYSTEM_PROMPT = PROMPT_PATH.read_text(encoding="utf-8")

# DeepSeek JSON mode needs the word json and the exact keys in the prompt
JSON_INSTRUCTION = """
Reply only with a JSON object with these keys:
sentiment (number from -1 to 1), frustration (number from 0 to 1),
is_sarcastic (true or false), is_passive_aggressive (true or false).
"""

TRANSIENT = ("429", "503", "unavailable", "overloaded", "timeout", "rate limit")


def _is_transient(error: Exception) -> bool:
    text = str(error).lower()
    return any(token in text for token in TRANSIENT)


class DeepSeekProvider(Provider):
    name = "deepseek"

    def __init__(self, model: str | None = None, max_retries: int = 4):
        self.client = OpenAI(
            api_key=os.environ["DEEPSEEK_API_KEY"],
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        )
        self.model = model or os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        self.max_retries = max_retries

    def classify(self, text: str) -> CommunicationScores:
        for attempt in range(self.max_retries):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT + JSON_INSTRUCTION},
                        {"role": "user", "content": text},
                    ],
                    response_format={"type": "json_object"},
                    temperature=0,
                )
                return CommunicationScores.model_validate_json(
                    resp.choices[0].message.content
                )
            except Exception as error:
                # retry transient overloads and rate limits, give up on the rest
                if not _is_transient(error) or attempt + 1 == self.max_retries:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError("unreachable")
