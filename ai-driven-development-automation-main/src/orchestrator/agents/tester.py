from orchestrator.agents.base import BaseAgent

class TesterAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            role="QA Engineer",
            system_instruction="Write robust pytest unit tests."
        )

    def generate_tests(self, code: str) -> str:
        return self.chat(f"Write pytest unit tests for this code:\n{code}")