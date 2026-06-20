"""Tests for the score schema and the provider selector. No network calls."""

import pytest

from enrichment.providers.base import CommunicationScores
from enrichment.providers.factory import make_provider


def test_scores_parse_valid():
    s = CommunicationScores.model_validate_json(
        '{"sentiment": -0.5, "frustration": 0.8, "is_sarcastic": true, "is_passive_aggressive": false}'
    )
    assert s.sentiment == -0.5
    assert s.frustration == 0.8
    assert s.is_sarcastic is True
    assert s.is_passive_aggressive is False


def test_scores_parse_invalid():
    with pytest.raises(Exception):
        CommunicationScores.model_validate_json("not json at all")


def test_factory_picks_gemini(monkeypatch):
    monkeypatch.setenv("ENRICH_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "dummy")
    assert make_provider().name == "gemini"


def test_factory_picks_deepseek(monkeypatch):
    monkeypatch.setenv("ENRICH_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "dummy")
    assert make_provider().name == "deepseek"


def test_factory_defaults_to_gemini(monkeypatch):
    monkeypatch.delenv("ENRICH_PROVIDER", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "dummy")
    assert make_provider().name == "gemini"
