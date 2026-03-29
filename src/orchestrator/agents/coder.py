import re
from typing import List

from ..agents.base import BaseAgent
from ..core.context import FeedbackItem, WorkflowContext
from ..core.guardrails import guardrail_check
from ..llm.gemini_client import GeminiClient, LLMError


class CoderAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Coder Agent")
        self.llm = GeminiClient()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Starting in {context.mode} mode...")

        try:
            unresolved = context.unresolved_feedback()
            if unresolved:
                return self._fix_code(context, unresolved)
            elif context.mode == "GENERATE":
                return self._generate_code(context)
            elif context.mode == "VALIDATE":
                return self._validate_code(context)
            elif context.mode == "HYBRID":
                return self._hybrid_code(context)
            else:
                context.success = False
                context.error_message = f"Unknown mode: {context.mode}"
                return context
        except LLMError as e:
            context.success = False
            context.error_message = f"[{self.name}] API Failed: {str(e)}"
            return context

    @staticmethod
    def apply_human_edit(context: WorkflowContext, filename: str, new_code: str) -> WorkflowContext:
        """Directly replace code with a human-provided version (no LLM call)."""
        context.snapshot_code()
        context.source_code[filename] = new_code
        # Mark all feedback that references this file as resolved
        for item in context.feedback_items:
            if not item.location or filename in item.location:
                item.resolved = True
        context.current_step = "CODE_EDITED_BY_HUMAN"
        context.success = True
        context.guardrail_warnings = []
        return context

    # ------------------------------------------------------------------
    # Structured fix  (Phase 2 — Step 4 & 5)
    # ------------------------------------------------------------------

    def _fix_code(self, context: WorkflowContext, feedback_items: List[FeedbackItem]) -> WorkflowContext:
        print(f"[{self.name}] Fixing code based on {len(feedback_items)} feedback items...")

        # Build a numbered issue list for the prompt
        issue_list = self._format_feedback_for_prompt(feedback_items)

        system_prompt = f"""You are a Senior Python Developer performing a **targeted code fix**.

**CRITICAL RULES — READ CAREFULLY:**
1. You will receive the current source code and a numbered list of issues.
2. Fix ONLY the issues listed below. Do NOT change any code that is not mentioned.
3. Preserve ALL existing:
   - Function/class names and signatures that are NOT flagged.
   - Docstrings and type hints that are NOT flagged.
   - Import statements that are still needed.
4. Do NOT add unit tests or `if __name__ == "__main__"` blocks.
5. Do NOT import `unittest` or `pytest`.
6. Output ONLY the complete fixed source file — no explanations, no markdown.

**ISSUES TO FIX:**
{issue_list}
"""
        fixed_source_code = {}

        # Only re-process files mentioned in feedback; preserve the rest as-is
        files_to_fix = self._files_needing_fix(context, feedback_items)

        for filename, code in context.source_code.items():
            if filename not in files_to_fix:
                fixed_source_code[filename] = code
                continue

            user_prompt = f"Current Code ({filename}):\n```python\n{code}\n```"
            fixed_code = self.llm.generate(system_prompt, user_prompt)

            if "```python" in fixed_code:
                fixed_code = fixed_code.split("```python")[1].split("```")[0].strip()
            fixed_source_code[filename] = fixed_code

        # Snapshot BEFORE overwriting so we can diff later
        context.snapshot_code()
        previous = context.previous_code()

        context.source_code = fixed_source_code

        # Run guardrail checks on each changed file
        context.guardrail_warnings = []
        if previous:
            for filename in files_to_fix:
                old = previous.get(filename, "")
                new = fixed_source_code.get(filename, "")
                if old and new:
                    warnings = guardrail_check(old, new, feedback_items, filename)
                    context.guardrail_warnings.extend(warnings)

        # Mark feedback items as resolved
        for item in feedback_items:
            item.resolved = True

        context.feedback_message = ""
        context.current_step = "CODE_FIXED"
        context.success = True
        return context

    # ------------------------------------------------------------------
    # Generation modes (unchanged logic, minor cleanup)
    # ------------------------------------------------------------------

    def _generate_code(self, context: WorkflowContext) -> WorkflowContext:
        system_prompt = """
You are a Senior Python Software Engineer.
Generate production-grade code.

**STRICT QUALITY STANDARDS:**
1. **PEP 8 Compliance:** Strictly follow PEP 8 naming (snake_case variables/functions).
2. **Google Style Docstrings:**
   - Summary line.
   - Args section with types and descriptions.
   - Returns section with type and description.
   - Example section.
3. **Type Hints:** Mandatory for all arguments and return values.
4. **No Main Block:** Do not include if __name__ == "__main__".

**Structure:**
FILENAME: <filename>.py
CODE:
<code>
"""
        user_prompt = f"Requirements: {context.requirements}"
        raw_response = self.llm.generate(system_prompt, user_prompt)

        filename, code = self._parse_response(raw_response)
        context.source_code[filename] = code
        context.current_step = "CODE_GENERATED"
        context.success = True
        return context

    def _validate_code(self, context: WorkflowContext) -> WorkflowContext:
        new_source_code = {}

        for filename, code in context.source_code.items():
            print(f"[{self.name}] Validating {filename}...")

            system_prompt = "You are a Code Auditor. Add type hints and docstrings. Output ONLY code."
            user_prompt = f"Code:\n{code}"
            improved_code = self.llm.generate(system_prompt, user_prompt)

            if "```python" in improved_code:
                improved_code = improved_code.split("```python")[1].split("```")[0].strip()

            new_source_code[filename] = improved_code

        context.source_code = new_source_code
        context.current_step = "CODE_GENERATED"
        context.success = True
        return context

    def _hybrid_code(self, context: WorkflowContext) -> WorkflowContext:
        new_source_code = {}

        for filename, code in context.source_code.items():
            print(f"[{self.name}] Completing {filename}...")

            system_prompt = "Complete the skeleton. Add type hints and docstrings. Output ONLY code."
            user_prompt = f"Skeleton:\n{code}\nRequirements: {context.requirements}"
            completed_code = self.llm.generate(system_prompt, user_prompt)

            if "```python" in completed_code:
                completed_code = completed_code.split("```python")[1].split("```")[0].strip()

            new_source_code[filename] = completed_code

        context.source_code = new_source_code
        context.current_step = "CODE_GENERATED"
        context.success = True
        return context

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _format_feedback_for_prompt(items: List[FeedbackItem]) -> str:
        """Build a numbered issue list string for the LLM prompt."""
        lines = []
        for idx, item in enumerate(items, 1):
            loc = f" at {item.location}" if item.location else ""
            lines.append(f"{idx}. [{item.severity.upper()}]{loc}: {item.description}")
        return "\n".join(lines)

    @staticmethod
    def _files_needing_fix(context: WorkflowContext, items: List[FeedbackItem]) -> set:
        """Determine which files are referenced by feedback items."""
        filenames = set()
        for item in items:
            if item.location:
                for fn in context.source_code:
                    if fn in item.location:
                        filenames.add(fn)
                        break
        # If no file could be matched, fix all files (safe fallback)
        if not filenames:
            filenames = set(context.source_code.keys())
        return filenames

    def _parse_response(self, raw_response):
        filename = "main.py"
        code = raw_response

        filename_match = re.search(r"FILENAME:\s*(.*\.py)", raw_response)
        if filename_match:
            filename = filename_match.group(1).strip()

        code_match = re.search(r"CODE:\s*([\s\S]*)", raw_response)
        if code_match:
            code = code_match.group(1).strip()

        if "```python" in code:
            code = code.split("```python")[1].split("```")[0].strip()

        return filename, code