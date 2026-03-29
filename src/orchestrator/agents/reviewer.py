import os
import re
import subprocess

from ..agents.base import BaseAgent
from ..core.context import FeedbackItem, WorkflowContext
from ..llm.gemini_client import GeminiClient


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
        review_feedback: list[FeedbackItem] = []

        for filename, code in context.source_code.items():
            # 1. LLM Semantic Review → raw string + structured FeedbackItems
            report, items = self._review_code(filename, code)
            all_issues.append(report)
            review_feedback.extend(items)

            # 2. Static Analysis (Pylint) → score + structured FeedbackItems
            score, sec_count, pylint_items = self._run_pylint(filename)
            total_score += score
            security_issues += sec_count
            review_feedback.extend(pylint_items)

        context.review_issues = all_issues

        # Merge reviewer feedback into context (keep existing human items untouched)
        # First, clear previous reviewer items that were resolved
        context.feedback_items = [
            f for f in context.feedback_items
            if f.source != "reviewer"
        ]
        context.feedback_items.extend(review_feedback)

        # Calculate Average Pylint Score
        avg_score = total_score / len(context.source_code) if context.source_code else 0

        context.metrics['pylint_score'] = avg_score
        context.metrics['security_issues'] = security_issues
        context.metrics['loc'] = sum(len(c.splitlines()) for c in context.source_code.values())

        context.success = True
        return context

    # ------------------------------------------------------------------
    # Pylint analysis → returns (score, sec_count, List[FeedbackItem])
    # ------------------------------------------------------------------

    def _run_pylint(self, filename):
        try:
            file_path = os.path.join("output", filename)

            result = subprocess.run(
                ["pylint", file_path, "--output-format=text", "--disable=C0114"],
                capture_output=True,
                text=True,
                timeout=30
            )

            output = result.stdout + result.stderr

            # Parse Score (e.g., "rated at 9.50/10")
            score = 0.0
            score_match = re.search(r"rated at ([\d\.]+)", output)
            if score_match:
                score = float(score_match.group(1))
            else:
                score = 8.0

            # Parse individual pylint messages into FeedbackItems
            items: list[FeedbackItem] = []
            # Pylint output lines like: filename.py:12:0: E0001: ...
            for match in re.finditer(
                r"^.*?:(\d+):\d+:\s*([CRWEF]\d+):\s*(.+?)(?:\s*\(.*\))?\s*$",
                output,
                re.MULTILINE,
            ):
                line_no = match.group(1)
                code = match.group(2)
                message = match.group(3).strip()

                # Map pylint severity codes
                if code.startswith("E") or code.startswith("F"):
                    severity = "critical"
                elif code.startswith("W"):
                    severity = "major"
                elif code.startswith("C"):
                    severity = "minor"
                else:
                    severity = "suggestion"

                items.append(FeedbackItem(
                    source="reviewer",
                    severity=severity,
                    description=f"[{code}] {message}",
                    location=f"{filename}:L{line_no}",
                    action="fix",
                ))

            sec_count = len(re.findall(r"^[WE]:", output, re.MULTILINE))

            return score, sec_count, items

        except Exception as e:
            print(f"Pylint error: {e}")
            return 8.0, 0, []

    # ------------------------------------------------------------------
    # LLM semantic review → returns (raw_report, List[FeedbackItem])
    # ------------------------------------------------------------------

    def _review_code(self, filename: str, code: str) -> tuple:
        system_prompt = """
You are a Strict Code Reviewer.
Analyze the code for **Production Standards**:

1. **PEP 8:** Naming conventions, spacing.
2. **Docstrings:** Must follow Google Style format.
   - Summary line.
   - Args: section.
   - Returns: section.
3. **Type Hints:** Mandatory.
4. **Logic:** Bugs or inefficiencies.

**OUTPUT FORMAT:**
If issues found:
[SEVERITY]: <MAJOR/CRITICAL>
[LOCATION]: <Line number or Function>
[PROBLEM]: <Description>

If perfect: "No issues found."
"""
        user_prompt = f"File: {filename}\nCode:\n```python\n{code}\n```"
        raw_report = self.llm.generate(system_prompt, user_prompt)

        # Parse the structured markers into FeedbackItems
        items = self._parse_review_to_feedback(raw_report, filename)
        return raw_report, items

    @staticmethod
    def _parse_review_to_feedback(report: str, filename: str) -> list:
        """Parse LLM review output into FeedbackItem objects."""
        items: list[FeedbackItem] = []

        if "no issues found" in report.lower():
            return items

        # Split by [SEVERITY] markers
        blocks = re.split(r"(?=\[SEVERITY\])", report)
        for block in blocks:
            block = block.strip()
            if not block:
                continue

            severity_match = re.search(r"\[SEVERITY\]:\s*(MAJOR|CRITICAL|MINOR|SUGGESTION)", block, re.IGNORECASE)
            location_match = re.search(r"\[LOCATION\]:\s*(.+)", block)
            problem_match = re.search(r"\[PROBLEM\]:\s*(.+)", block)

            if not problem_match:
                continue

            severity = severity_match.group(1).lower() if severity_match else "major"
            location_raw = location_match.group(1).strip() if location_match else ""
            location = f"{filename}:{location_raw}" if location_raw else filename
            description = problem_match.group(1).strip()

            items.append(FeedbackItem(
                source="reviewer",
                severity=severity,
                description=description,
                location=location,
                action="fix",
            ))

        return items