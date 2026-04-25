from orchestrator.agents.base import BaseAgent


class ReviewerAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            role="Senior Reviewer",
            system_instruction="""Output a code review report. 
            Use this format EXACTLY:
            [SEVERITY]: MAJOR/MINOR
            [LOCATION]: Function/Line
            [PROBLEM]: Description
            [SUGGESTION]: Fix
            No markdown backticks."""
        )

    def review_code(self, code: str) -> str:
        return self.chat(f"Review this code for logic and efficiency:\n{code}")
