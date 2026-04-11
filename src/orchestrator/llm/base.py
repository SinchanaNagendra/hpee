"""Abstract base class for LLM clients."""

from abc import ABC, abstractmethod
from typing import Optional


class BaseLLMClient(ABC):
    """Interface that all LLM client implementations must follow."""

    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_retries: int = 3,
        response_schema: Optional[dict] = None,
    ) -> str:
        """Send a prompt to the LLM and return the text response.

        Args:
            system_prompt: The system-level instruction.
            user_prompt: The user-level message.
            max_retries: Maximum number of retry attempts on transient errors.
            response_schema: Optional JSON schema for structured output.

        Returns:
            The LLM's text response.

        Raises:
            LLMError: On API failures or exhausted retries.
        """
        ...
