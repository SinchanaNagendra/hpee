# src/orchestrator/llm/gemini_client.py
import re
import time
from typing import Optional
from openai import OpenAI, RateLimitError, APIError
from orchestrator.config import settings

class LLMError(Exception):
    """Custom exception for LLM failures."""
    pass

class GeminiClient:
    def __init__(self):
        settings.validate()
        self.client = OpenAI(
            api_key=settings.GEMINI_API_KEY,
            base_url=settings.GEMINI_BASE_URL
        )
        self.model = settings.GEMINI_MODEL

    @staticmethod
    def _sanitize(text: str) -> str:
        """Strip control‑character tokens (e.g. <ctrl63>) that some models inject."""
        text = re.sub(r'<ctrl\d+>', '', text)
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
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
                    request_kwargs["response_format"] = {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "coder_response",
                            "schema": response_schema,
                            "strict": True,
                        },
                    }

                response = self.client.chat.completions.create(
                    **request_kwargs,
                )
                content = response.choices[0].message.content or ""
                return self._sanitize(content)

            except RateLimitError as e:
                retries += 1
                wait_time = 30  # Wait 30 seconds on rate limit
                print(f"Rate limit hit. Retrying in {wait_time}s... ({retries}/{max_retries})")
                time.sleep(wait_time)
                
            except APIError as e:
                raise LLMError(f"API Error: {str(e)}")
            except Exception as e:
                raise LLMError(f"Unexpected LLM error: {str(e)}") from e
        
        raise LLMError("Max retries reached. Please check your API quota.")
