"""Factory for creating LLM client instances."""

from typing import Optional

from ..config import settings
from ..exceptions import ConfigurationError
from .base import BaseLLMClient
from .cost_tracker import CostTracker
from .gemini_client import GeminiClient
from .openai_client import OpenAIClient


def create_llm_client(
    provider: Optional[str] = None,
    cost_tracker: Optional[CostTracker] = None,
) -> BaseLLMClient:
    """Create an LLM client based on configuration.

    Args:
        provider: "openai" or "gemini". Defaults to settings.LLM_PROVIDER.
        cost_tracker: Optional CostTracker to attach for usage monitoring.

    Returns:
        Configured BaseLLMClient instance.

    Raises:
        ConfigurationError: If provider is unknown or required config is missing.
    """
    provider = (provider or settings.LLM_PROVIDER).lower()

    if provider == "gemini":
        client = GeminiClient()
    elif provider == "openai":
        client = OpenAIClient()
    else:
        raise ConfigurationError(
            f"Unknown LLM provider: {provider!r}. Use 'gemini' or 'openai'."
        )

    if cost_tracker is not None:
        client.set_cost_tracker(cost_tracker)

    return client
