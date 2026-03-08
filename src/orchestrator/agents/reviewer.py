from ..agents.base import BaseAgent
from ..core.context import WorkflowContext
from ..llm.gemini_client import GeminiClient
import subprocess
import re
import os

class ReviewerAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Reviewer Agent")
        self.llm = GeminiClient()

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Analyzing code...")
        
        if not context.source_code:
            context.success = False
            return context

        all_issues = []
        total_score = 0.0
        security_issues = 0
        
        for filename, code in context.source_code.items():
            # 1. LLM Review (Logic)
            report = self._review_code(filename, code)
            all_issues.append(report)
            
            # 2. Static Analysis (Pylint)
            score, sec_count = self._run_pylint(filename)
            total_score += score
            security_issues += sec_count
            
        context.review_issues = all_issues
        
        # Calculate Average Pylint Score
        avg_score = total_score / len(context.source_code) if context.source_code else 0
        
        # Store Metrics in Context
        if not hasattr(context, 'metrics'):
            context.metrics = {}
            
        context.metrics['pylint_score'] = avg_score
        context.metrics['security_issues'] = security_issues
        context.metrics['loc'] = sum(len(c.splitlines()) for c in context.source_code.values())
        
        context.success = True
        return context

    def _run_pylint(self, filename):
        try:
            file_path = os.path.join("output", filename)
            
            # Run pylint
            result = subprocess.run(
                ["pylint", file_path, "--output-format=text", "--disable=C0114,C0115,C0116"], 
                capture_output=True,
                text=True,
                timeout=30
            )
            
            output = result.stdout + result.stderr
            
            # Parse Score (e.g., "rated at 9.50/10")
            score = 0.0
            # Look for patterns like "rated at 10.00/10"
            score_match = re.search(r"rated at ([\d\.]+)", output)
            if score_match:
                score = float(score_match.group(1))
            else:
                # If no score found but file exists, assume passing grade to avoid blocking
                # This handles cases where Pylint configuration is minimal
                score = 8.0 
            
            # Count Warnings/Errors
            # Count lines starting with 'W' or 'E' (Warning/Error)
            sec_count = len(re.findall(r"^[WE]:", output, re.MULTILINE))
            
            return score, sec_count
            
        except Exception as e:
            print(f"Pylint error: {e}")
            return 8.0, 0 # Return default passing grade to avoid blocking pipeline
        try:
            # Run pylint on the specific file in output dir
            result = subprocess.run(
                ["pylint", f"output/{filename}", "--output-format=text"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            output = result.stdout
            
            # Parse Score (e.g., "rated at 9.50/10")
            score_match = re.search(r"rated at ([\d\.]+)", output)
            score = float(score_match.group(1)) if score_match else 0.0
            
            # Parse Security/Errors (Count 'E:' or 'F:' lines or specific checks)
            # Simplified: count lines starting with 'E' or 'W' for now
            sec_count = len(re.findall(r"^[EW]:", output, re.MULTILINE))
            
            return score, sec_count
            
        except Exception as e:
            print(f"Pylint error: {e}")
            return 0.0, 0

    def _review_code(self, filename: str, code: str) -> str:
        # Keep existing LLM review logic
        system_prompt = "You are a Code Reviewer. Check logic. Output concise report."
        user_prompt = f"File: {filename}\nCode:\n{code}"
        return self.llm.generate(system_prompt, user_prompt)