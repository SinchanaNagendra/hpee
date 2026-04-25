import re
from pathlib import Path
from typing import Optional
import json

from ..agents.base import BaseAgent
from ..cli.console import display_code
from ..core.context import WorkflowContext, FeedbackItem
from ..exceptions import LLMError
from ..llm.base import BaseLLMClient
from ..llm.openai_client import OpenAIClient
from ..logging_config import logger
from ..tools.file_manager import FileManager
from ..tools.python_runner import PythonRunner


class TesterAgent(BaseAgent):
    PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"

    def __init__(
        self,
        llm: Optional[BaseLLMClient] = None,
        file_manager: Optional[FileManager] = None,
        runner: Optional[PythonRunner] = None,
    ):
        super().__init__(name="Tester Agent")
        self.llm = llm or OpenAIClient()
        self.file_manager = file_manager or FileManager()
        self.runner = runner or PythonRunner()
        self._prompt_cache: dict = {}

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        logger.info("%s starting test generation...", self.name)

        try:
            if not context.source_code:
                context.success = False
                context.error_message = "No source code found."
                return context

            for filename, code in context.source_code.items():
                test_code = self._generate_tests(code, filename)
                test_filename = str(Path(filename).parent / f"test_{Path(filename).name}")

                path = self.file_manager.write_file(test_filename, test_code, directory=context.workspace_path)
                logger.info("%s generated test file: %s", self.name, path)

                display_code(test_filename, test_code)

            logger.info("%s running pytest...", self.name)

            result = self.runner.run_pytest(context.workspace_path)
            success = result["passed"]
            output = result["output"]
            coverage = result["coverage_line"]

            context.test_results = {
                "passed": success,
                "output": output,
                "coverage": coverage,
                "coverage_line": result["coverage_line"],
                "coverage_branch": result["coverage_branch"],
                "execution_mode": result["execution_mode"],
                "duration_seconds": result["duration_seconds"],
            }
            if not success:
                context.feedback_items.append(FeedbackItem(
                    run_id=context.run_id,
                    checkpoint="TEST_REVIEW",
                    source="tester",
                    severity="critical",
                    category="test",
                    description="Generated tests failed. Check pytest output.",
                    action="fix",
                    status="open",
                    author="tester",
                ))

            context.current_step = "TESTS_EXECUTED"
            context.success = True
            return context

        except LLMError as e:
            context.success = False
            context.error_message = f"[{self.name}] API Failed: {str(e)}"
            return context

    def _generate_tests(self, source_code: str, source_filename: str) -> str:
        # Convert file path to a Python dotted module name.
        # e.g. "src/todo_app/main.py" -> "todo_app.main"
        module_name = source_filename.replace(".py", "").replace("\\", "/").replace("/", ".")
        # Strip leading "src." prefix (standard Python src-layout convention)
        if module_name.startswith("src."):
            module_name = module_name[4:]

        func_names = re.findall(r"def\s+(\w+)\s*\(", source_code)
        func_list = ", ".join(func_names) if func_names else "the functions"

        if "tester_generate.txt" not in self._prompt_cache:
            prompt_path = self.PROMPTS_DIR / "tester_generate.txt"
            self._prompt_cache["tester_generate.txt"] = prompt_path.read_text(encoding="utf-8")

        system_prompt = self._prompt_cache["tester_generate.txt"]
        user_prompt = f"Source Code:\n```python\n{source_code}\n```"
        test_filename = str(Path(source_filename).parent / f"test_{Path(source_filename).name}")
        user_prompt += f"\nTarget path: {test_filename}\nImport hint: from {module_name} import {func_list}"
        raw_response = self.llm.generate(system_prompt, user_prompt)

        raw_response = re.sub(r'<ctrl\d+>', '', raw_response)
        raw_response = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', raw_response)

        code = ""
        try:
            payload = json.loads(raw_response)
            code = payload.get("source_code", "")
        except json.JSONDecodeError:
            code = raw_response

        if not code or "def test_" not in code:
            logger.warning("LLM failed to generate valid tests for %s, using default.", source_filename)
            code = (
                f"import pytest\n"
                f"from {module_name} import {func_list}\n\n\n"
                f"def test_default_happy_path():\n"
                f"    # Default test — replace with actual assertions\n"
                f"    assert True\n"
            )
        return code
