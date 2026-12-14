"""LLM provider adapters."""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.integrations.llm.mock_provider import MockLLMProvider


def get_llm_provider() -> Any:
    settings = get_settings()
    provider = (settings.llm_provider or "mock").lower()
    if provider in {"mock", "none", ""}:
        return MockLLMProvider()
    # Real OpenAI/Anthropic adapters arrive when keys are configured in later phases.
    # Fall back to mock rather than inventing completions.
    return MockLLMProvider()
