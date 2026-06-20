"""Pick the enrichment provider from the environment.

ENRICH_PROVIDER chooses the model behind the same interface, gemini by
default. The imports are local so we only load the sdk we actually use.
"""

import os

from .base import Provider


def make_provider() -> Provider:
    choice = os.getenv("ENRICH_PROVIDER", "gemini").lower()
    if choice == "deepseek":
        from .deepseek import DeepSeekProvider

        return DeepSeekProvider()
    from .gemini import GeminiProvider

    return GeminiProvider()
