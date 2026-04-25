from orchestrator.agents.base import BaseAgent


class ValidatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(role="Validator",
                         system_instruction="Check if code and tests match requirements. Output 'STATUS: PASSED' or 'STATUS: FAILED' with reasons.")

    def validate(self, code, tests):
        return self.chat(f"Validate this implementation:\nCODE:\n{code}\nTESTS:\n{tests}")
