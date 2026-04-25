import os
import time
from src.orchestrator.agents.coder import Coder
from src.orchestrator.agents.tester import TesterAgent
from src.orchestrator.agents.reviewer import ReviewerAgent
# Adjust these imports if your tester/reviewer files use different names


class AutonomousWorkflow:
    def __init__(self):
        self.coder = Coder()
        self.tester = TesterAgent()
        self.reviewer = ReviewerAgent()

    def robust_call(self, agent_func, *args, label="Agent"):
        """Retries automatically if Groq hits a rate limit."""
        for attempt in range(5):
            response = agent_func(*args)
            if "429" in response or "rate_limit" in response.lower():
                print(f"[!] {label} Rate Limited. Waiting 10s...")
                time.sleep(10)
                continue
            return response
        return f"CRITICAL_FAILURE: {label} failed."

    async def run(self, task: str):
        print(f"🚀 Starting Groq-powered Workflow for: {task}")

        # Phase 1: Code
        code = self.robust_call(self.coder.generate_code, task, label="Coder")
        with open("output_code.py", "w") as f:
            f.write(code)
        print("✔ Phase 1: Code Generated.")

        # Phase 2: Tests
        tests = self.robust_call(
            self.tester.generate_tests, code, label="Tester")
        with open("output_tests.py", "w") as f:
            f.write(tests)
        print("✔ Phase 2: Tests Generated.")

        print("✔ Workflow Complete.")
