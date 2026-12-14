"""LLM provider adapters with prompt-injection hardening."""

from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.integrations.llm.mock_provider import MockLLMProvider
from app.integrations.llm.safety import safe_system_preamble, sanitize_llm_context


class SafeLLMProvider:
    """Wrapper that sanitizes context/system prompts before calling the inner provider."""

    def __init__(self, inner: Any):
        self._inner = inner
        self.name = getattr(inner, "name", "llm")

    def complete_json(self, *, system: str, user: str, context: dict[str, Any]) -> dict[str, Any]:
        settings = get_settings()
        safe_system = system
        safe_context = context
        if settings.prompt_injection_hardening:
            safe_system = f"{safe_system_preamble()}\n{system}".strip()
            safe_context = sanitize_llm_context(context)
        result = self._inner.complete_json(system=safe_system, user=user, context=safe_context)
        if isinstance(result, dict):
            result.setdefault("safety", {"prompt_injection_hardening": settings.prompt_injection_hardening})
        return result


def get_llm_provider() -> Any:
    settings = get_settings()
    provider = (settings.llm_provider or "mock").lower()
    if provider in {"mock", "none", ""}:
        inner: Any = MockLLMProvider()
    else:
        # Real OpenAI/Anthropic adapters arrive when keys are configured.
        # Fall back to mock rather than inventing completions.
        inner = MockLLMProvider()
    return SafeLLMProvider(inner)
