from ..agents.base import BaseAgent
from ..core.context import WorkflowContext

class ValidatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Validator Agent")

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Running validation checks...")
        
        feedback = []
        
        if not context.test_results.get("passed"):
            feedback.append(f"Tests Failed:\n{context.test_results.get('output')}")

        for issue in context.review_issues:
            if "MAJOR" in issue or "CRITICAL" in issue:
                feedback.append(f"Review Issues:\n{issue}")

        if feedback:
            context.success = False
            context.feedback_message = "\n".join(feedback)
            print(f"[{self.name}] Failed.")
        else:
            context.success = True
            context.current_step = "READY_TO_MERGE"
            print(f"[{self.name}] Passed.")
            
        return context