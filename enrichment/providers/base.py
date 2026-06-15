"""Provider agnostic interface for the semantic enrichment.

Every provider returns the same small set of scores, so the rest of the
pipeline does not care whether the model is Gemini, a local Ollama model or
anything else. To add a provider, subclass Provider and implement classify.
"""

from abc import ABC, abstractmethod

from pydantic import BaseModel, Field


class CommunicationScores(BaseModel):
    sentiment: float = Field(
        description="overall sentiment, -1 very negative to 1 very positive"
    )
    frustration: float = Field(
        description="amount of frustration, 0 none to 1 extreme"
    )
    is_sarcastic: bool = Field(description="true if the message is sarcastic")
    is_passive_aggressive: bool = Field(
        description="true if the message is polite on the surface but hostile underneath"
    )


class Provider(ABC):
    name: str
    model: str

    @abstractmethod
    def classify(self, text: str) -> CommunicationScores:
        ...
