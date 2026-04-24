"""OpenAI LLM client implementation."""

import random
import re
import time
from typing import Optional

from openai import APIConnectionError, APIError, APITimeoutError, OpenAI, RateLimitError

from .base import BaseLLMClient
from ..config import settings
from ..exceptions import LLMError
from ..logging_config import logger


class OpenAIClient(BaseLLMClient):
    def __init__(self):
        super().__init__()
        settings.validate_openai()
        self.client = OpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_BASE_URL,
        )
        self.model = settings.OPENAI_MODEL
        self._provider_name = "openai"

    @staticmethod
    def _sanitize(text: str) -> str:
        text = re.sub(r"<ctrl\d+>", "", text)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        return text

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        max_retries: int = 3,
        response_schema: Optional[dict] = None,
    ) -> str:
        retries = 0
        while retries < max_retries:
            try:
                request_kwargs = {
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.3,
                }
                if response_schema is not None:
                    request_kwargs["response_format"] = {"type": "json_object"}
                    request_kwargs["max_tokens"] = 65536

                response = self.client.chat.completions.create(**request_kwargs)

                prompt_tokens = getattr(response.usage, "prompt_tokens", 0) or 0
                completion_tokens = getattr(response.usage, "completion_tokens", 0) or 0
                self._report_usage(self.model, prompt_tokens, completion_tokens)

                content = response.choices[0].message.content or ""
                return self._sanitize(content)

            except RateLimitError:
                retries += 1
                wait_time = min(30, 2**retries) + random.uniform(0, 1)
                logger.warning(
                    "Rate limit hit. Retrying in %.1fs... (%d/%d)",
                    wait_time,
                    retries,
                    max_retries,
                )
                time.sleep(wait_time)

            except (APITimeoutError, APIConnectionError):
                retries += 1
                wait_time = min(30, 2**retries) + random.uniform(0, 1)
                logger.warning(
                    "Transient error. Retrying in %.1fs... (%d/%d)",
                    wait_time,
                    retries,
                    max_retries,
                )
                time.sleep(wait_time)

            except APIError as e:
                raise LLMError(f"API Error: {e}") from e
            except Exception as e:
                raise LLMError(f"Unexpected LLM error: {e}") from e

        raise LLMError("Max retries reached. Please check your API quota.")
