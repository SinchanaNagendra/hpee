from orchestrator.agents.base import BaseAgent


class CoderAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            role="Senior Python Developer",
            system_instruction="Output ONLY clean Python code. No markdown blocks, no explanations."
        )

    def generate_code(self, task: str) -> str:
        return self.chat(f"Write a Python script for: {task}")
