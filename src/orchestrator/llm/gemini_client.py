# src/orchestrator/llm/gemini_client.py
import random
import re
import time
from typing import Optional

from openai import APIConnectionError, APIError, APITimeoutError, OpenAI, RateLimitError

from .base import BaseLLMClient
from ..config import settings
from ..exceptions import LLMError
from ..logging_config import logger

# Gemini 2.5 Flash supports up to 65536 output tokens.
# Using a generous default so large project generations don't get truncated.
_DEFAULT_MAX_OUTPUT_TOKENS = 65536


class GeminiClient(BaseLLMClient):
    def __init__(self):
        super().__init__()
        settings.validate()
        self.client = OpenAI(
            api_key=settings.GEMINI_API_KEY,
            base_url=settings.GEMINI_BASE_URL,
        )
        self.model = settings.GEMINI_MODEL
        self._provider_name = "gemini"

    @staticmethod
    def _sanitize(text: str) -> str:
        """Strip control-character tokens that some models inject."""
        text = re.sub(r'<ctrl\d+>', '', text)
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
        return text

    @staticmethod
    def _try_repair_json(text: str) -> str:
        """Attempt to repair truncated JSON responses.

        Handles common truncation patterns where the model ran out of tokens
        mid-response, leaving unterminated strings or missing closing braces.
        """
        text = text.rstrip()

        # Strip trailing incomplete key-value pairs (e.g. `"path": "some/pa`)
        # by walking back to the last complete JSON value boundary.
        # We try progressively more aggressive repairs.

        # 1. If the text ends mid-string, close the string
        if text.count('"') % 2 != 0:
            # Find the last unmatched quote and truncate everything after it
            last_quote = text.rfind('"')
            text = text[:last_quote] + '"'

        # 2. Remove any trailing comma (which would be left after truncation)
        text = re.sub(r',\s*$', '', text)

        # 3. Close any open arrays and objects
        open_braces = text.count('{') - text.count('}')
        open_brackets = text.count('[') - text.count(']')

        # If we're inside an incomplete object entry, remove it
        # e.g. `{"path": "file.py", "source_code": "..."}` is fine
        # but  `{"path": "file.py", "source_code": "..."},\n    {"path":` is not
        # Try to find the last complete object in an array
        if open_braces > 0 or open_brackets > 0:
            # Remove trailing incomplete object (starts with { but no matching })
            last_complete_brace = text.rfind('}')
            last_open_brace = text.rfind('{')
            if last_open_brace > last_complete_brace:
                # There's an unclosed { — remove everything from it
                text = text[:last_open_brace].rstrip().rstrip(',')

            # Recount after trimming
            open_braces = text.count('{') - text.count('}')
            open_brackets = text.count('[') - text.count(']')

            # Remove trailing commas again
            text = re.sub(r',\s*$', '', text)

            # Close remaining open brackets/braces
            text += ']' * max(0, open_brackets)
            text += '}' * max(0, open_braces)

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
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.3,
                }
                if response_schema is not None:
                    request_kwargs["response_format"] = {"type": "json_object"}
                    request_kwargs["max_tokens"] = _DEFAULT_MAX_OUTPUT_TOKENS

                response = self.client.chat.completions.create(
                    **request_kwargs,
                )

                prompt_tokens = getattr(response.usage, "prompt_tokens", 0) or 0
                completion_tokens = getattr(response.usage, "completion_tokens", 0) or 0
                self._report_usage(self.model, prompt_tokens, completion_tokens)

                # Check for truncated responses
                finish_reason = getattr(response.choices[0], "finish_reason", "stop")
                content = response.choices[0].message.content or ""
                content = self._sanitize(content)

                if finish_reason == "length" and response_schema is not None:
                    logger.warning(
                        "Response truncated (finish_reason=length, %d tokens). "
                        "Attempting JSON repair...",
                        completion_tokens,
                    )
                    content = self._try_repair_json(content)

                return content

            except RateLimitError:
                retries += 1
                wait_time = min(30, 2 ** retries) + random.uniform(0, 1)
                logger.warning("Rate limit hit. Retrying in %.1fs... (%d/%d)", wait_time, retries, max_retries)
                time.sleep(wait_time)

            except (APITimeoutError, APIConnectionError):
                retries += 1
                wait_time = min(30, 2 ** retries) + random.uniform(0, 1)
                logger.warning("Transient error. Retrying in %.1fs... (%d/%d)", wait_time, retries, max_retries)
                time.sleep(wait_time)

            except APIError as e:
                raise LLMError(f"API Error: {str(e)}") from e
            except Exception as e:
                raise LLMError(f"Unexpected LLM error: {str(e)}") from e

        raise LLMError("Max retries reached. Please check your API quota.")
