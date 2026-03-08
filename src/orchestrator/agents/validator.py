# src/orchestrator/agents/validator.py
from ..agents.base import BaseAgent
from ..core.context import WorkflowContext

class ValidatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Validator Agent")

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Running final validation checks...")
        
        # 1. Verify Tests Passed
        if not context.test_results.get("passed"):
            context.success = False
            context.error_message = "Cannot validate: Tests failed."
            return context

        # 2. Enforce Quality Gates
        if context.review_issues:
            for issue in context.review_issues:
                # Halt pipeline on MAJOR or CRITICAL code quality issues
                if "CRITICAL" in issue or "MAJOR" in issue:
                    context.success = False
                    context.error_message = "Validation Failed: Code does not meet production standards (Type hints/Docs missing)."
                    print(f"[{self.name}] ❌ Validation Failed.")
                    return context
        
        # 3. All checks passed
        print(f"[{self.name}] ✅ Validation Complete. Ready for Merge.")
        context.current_step = "READY_TO_MERGE"
        context.success = True
        return context