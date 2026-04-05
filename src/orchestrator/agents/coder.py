import json
from pathlib import Path
from typing import List

from ..agents.base import BaseAgent
from ..core.context import FeedbackItem, WorkflowContext
from ..core.guardrails import guardrail_check
from ..llm.gemini_client import GeminiClient, LLMError


class CoderAgent(BaseAgent):
    CODE_RESPONSE_SCHEMA = {
        "type": "object",
        "properties": {
            "filename": {"type": "string"},
            "source_code": {"type": "string"},
        },
        "required": ["filename", "source_code"],
        "additionalProperties": False,
    }

    PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"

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
        system_prompt = self._load_prompt("coder_fix.txt", issue_list=issue_list)
        fixed_source_code = {}

        # Only re-process files mentioned in feedback; preserve the rest as-is
        files_to_fix = self._files_needing_fix(context, feedback_items)

        for filename, code in context.source_code.items():
            if filename not in files_to_fix:
                fixed_source_code[filename] = code
                continue

            user_prompt = (
                f"Target filename: {filename}\n"
                f"Current code:\n{code}\n"
                "Return JSON only."
            )
            raw_response = self.llm.generate(
                system_prompt,
                user_prompt,
                response_schema=self.CODE_RESPONSE_SCHEMA,
            )
            _, fixed_code = self._parse_structured_response(raw_response, default_filename=filename)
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
        system_prompt = self._load_prompt("coder_generate.txt")
        user_prompt = f"Requirements: {context.requirements}"
        raw_response = self.llm.generate(
            system_prompt,
            user_prompt,
            response_schema=self.CODE_RESPONSE_SCHEMA,
        )

        filename, code = self._parse_structured_response(raw_response)
        context.source_code[filename] = code
        context.current_step = "CODE_GENERATED"
        context.success = True
        return context

    def _validate_code(self, context: WorkflowContext) -> WorkflowContext:
        new_source_code = {}

        for filename, code in context.source_code.items():
            print(f"[{self.name}] Validating {filename}...")

            system_prompt = (
                "You are a Code Auditor. Add type hints and docstrings. "
                "Return JSON only with keys filename and source_code."
            )
            user_prompt = (
                f"Target filename: {filename}\n"
                f"Code:\n{code}"
            )
            raw_response = self.llm.generate(
                system_prompt,
                user_prompt,
                response_schema=self.CODE_RESPONSE_SCHEMA,
            )
            _, improved_code = self._parse_structured_response(raw_response, default_filename=filename)
            new_source_code[filename] = improved_code

        context.source_code = new_source_code
        context.current_step = "CODE_GENERATED"
        context.success = True
        return context

    def _hybrid_code(self, context: WorkflowContext) -> WorkflowContext:
        new_source_code = {}

        for filename, code in context.source_code.items():
            print(f"[{self.name}] Completing {filename}...")

            system_prompt = (
                "Complete the skeleton. Add type hints and docstrings. "
                "Return JSON only with keys filename and source_code."
            )
            user_prompt = (
                f"Target filename: {filename}\n"
                f"Skeleton:\n{code}\n"
                f"Requirements: {context.requirements}"
            )
            raw_response = self.llm.generate(
                system_prompt,
                user_prompt,
                response_schema=self.CODE_RESPONSE_SCHEMA,
            )
            _, completed_code = self._parse_structured_response(raw_response, default_filename=filename)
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

    def _load_prompt(self, prompt_name: str, **kwargs) -> str:
        prompt_path = self.PROMPTS_DIR / prompt_name
        try:
            content = prompt_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise LLMError(f"Prompt file unavailable: {prompt_path} ({exc})") from exc
        return content.format(**kwargs) if kwargs else content

    @staticmethod
    def _parse_structured_response(raw_response: str, default_filename: str = "main.py"):
        try:
            payload = json.loads(raw_response)
        except json.JSONDecodeError as exc:
            raise LLMError(f"Invalid JSON response from model: {exc}") from exc

        filename = payload.get("filename")
        source_code = payload.get("source_code")

        if not isinstance(filename, str) or not filename.strip():
            filename = default_filename
        elif not filename.endswith(".py"):
            filename = f"{filename}.py"
        if not isinstance(source_code, str) or not source_code.strip():
            raise LLMError("Model response missing non-empty 'source_code' string.")

        return filename.strip(), source_code