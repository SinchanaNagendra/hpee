import os
import time  # Essential for retries and latency tracking
from groq import Groq
from orchestrator.utils.logger import get_logger


class BaseAgent:
    def __init__(self, role):
        self.role = role
        self.logger = get_logger(role)
        self.client = Groq(api_key=os.getenv("GROQ_API_KEY"))

    def chat(self, prompt, state, retries=3):
        for attempt in range(retries):
            start_time = time.time()
            try:
                # US-010: Adaptive model selection (Fallback to 8b on last try)
                model = "llama-3.3-70b-versatile" if attempt < 2 else "llama3-8b-8192"

                response = self.client.chat.completions.create(
                    messages=[
                        {"role": "system",
                            "content": f"You are a {self.role}. Provide raw content only."},
                        {"role": "user", "content": prompt}
                    ],
                    model=model,
                    temperature=0.1
                )

                # US-003: Update global token count
                state.add_usage(response.usage.total_tokens)

                duration = time.time() - start_time
                state.log_step(self.role, duration)

                content = response.choices[0].message.content
                self.logger.info(
                    f"Success | Attempt {attempt+1} | {duration:.2f}s")
                return content

            except Exception as e:
                wait = (attempt + 1) * 2
                self.logger.error(f"Attempt {attempt+1} failed: {e}")
                if attempt == retries - 1:
                    return f"ERROR: Agent {self.role} failed."
                time.sleep(wait)
