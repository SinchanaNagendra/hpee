# src/orchestrator/agents/validator.py
import os
from ..agents.base import BaseAgent
from ..core.context import WorkflowContext
from ..llm.gemini_client import GeminiClient
from ..tools.python_runner import PythonRunner

class ValidatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Validator Agent")
        self.runner = PythonRunner()

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Running final validation checks...")
        
        # 1. Verify Tests Passed previously
        if not context.test_results.get("passed"):
            context.success = False
            context.error_message = "Cannot validate: Tests failed."
            return context

        # 2. Check Documentation (Simple check for README)
        # (In a real system, you might generate a README here)
        
        # 3. Run Linter (pylint) as a final gate
        # For now, we rely on the previous test pass.
        
        print(f"[{self.name}] ✅ Validation Complete. Ready for Merge.")
        context.current_step = "READY_TO_MERGE"
        context.success = True
        return context