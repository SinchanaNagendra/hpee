# src/orchestrator/agents/reviewer.py
from ..agents.base import BaseAgent
from ..core.context import WorkflowContext
from ..llm.gemini_client import GeminiClient, LLMError

class ReviewerAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Reviewer Agent")
        self.llm = GeminiClient()

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Analyzing code quality & security...")
        
        try:
            if not context.source_code:
                context.success = False
                context.error_message = "No source code to review."
                return context

            all_issues = []
            
            # Review each file
            for filename, code in context.source_code.items():
                report = self._review_code(filename, code)
                all_issues.append(report)
            
            context.review_issues = all_issues
            context.current_step = "REVIEWED"
            
            # Check for critical issues
            critical_count = sum(1 for r in all_issues if "CRITICAL" in r)
            
            if critical_count > 0:
                print(f"[{self.name}] ⚠️ Found {critical_count} critical issues.")
                # In a strict mode, we might set success = False here.
                # For now, we just warn.
            else:
                print(f"[{self.name}] ✅ Code review passed.")

            context.success = True
            return context

        except LLMError as e:
            context.success = False
            context.error_message = f"[{self.name}] API Failed: {str(e)}"
            return context

    def _review_code(self, filename: str, code: str) -> str:
        system_prompt = """
You are a Senior Code Reviewer. Analyze the provided Python code.
Look for:
1. Security vulnerabilities (e.g., injection risks, hardcoded secrets).
2. Logic errors or edge cases not handled.
3. Performance issues (e.g., O(n^2) loops).
4. Style issues (PEP 8 violations).

Output format:
[ISSUE SEVERITY]: [Description of issue]
[LINE]: [Line number or range]
[SUGGESTION]: [How to fix it]

If no issues found, output: "No issues found."
"""
        user_prompt = f"File: {filename}\nCode:\n```python\n{code}\n```"
        
        return self.llm.generate(system_prompt, user_prompt)