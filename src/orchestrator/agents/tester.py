# src/orchestrator/agents/tester.py
import re
from ..agents.base import BaseAgent
from ..core.context import WorkflowContext
from ..llm.gemini_client import GeminiClient, LLMError
from ..tools.file_manager import FileManager
from ..tools.python_runner import PythonRunner

class TesterAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Tester Agent")
        self.llm = GeminiClient()
        self.file_manager = FileManager()
        self.runner = PythonRunner()

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Starting test generation...")
        
        try:
            if not context.source_code:
                context.success = False
                context.error_message = "No source code found in context."
                return context

            for filename, code in context.source_code.items():
                test_code = self._generate_tests(code, filename)
                test_filename = f"test_{filename}"
                path = self.file_manager.write_file(test_filename, test_code, directory="output")
                print(f"[{self.name}] Generated test file: {path}")

            print(f"[{self.name}] Running pytest...")
            success, output = self.runner.run_pytest("output")
            
            context.test_results = {"passed": success, "output": output}
            context.current_step = "TESTS_EXECUTED"
            
            if success:
                print(f"[{self.name}] ✅ Tests Passed!")
                context.success = True
            else:
                print(f"[{self.name}] ❌ Tests Failed.\n{output}")
                context.success = True 

            return context

        except LLMError as e:
            context.success = False
            context.error_message = f"[{self.name}] API Failed: {str(e)}"
            return context
        except Exception as e:
            context.success = False
            context.error_message = f"[{self.name}] Unexpected Error: {str(e)}"
            return context

    def _generate_tests(self, source_code: str, source_filename: str) -> str:
        module_name = source_filename.replace(".py", "")
        
        system_prompt = f"""
You are a QA Engineer. Write comprehensive pytest unit tests.

**STRATEGY:**
1. **Behavior Analysis:** Analyze the provided code.
   - Does it have error handling (raises)? -> Test for errors.
   - Does it perform logic/math? -> Verify the logic.
   - Does it lack error handling? -> Do NOT test for errors.

2. **Ground Truth Logic:**
   - For calculations/logic, DO NOT hardcode expected values.
   - Use Python's standard library to calculate the expected result dynamically.
   - Example: `expected = len(s); assert func(s) == expected`

3. **Generic Coverage:**
   - Test standard inputs (Happy Path).
   - Test edge cases (empty, zero, negatives).
   - Test invalid types ONLY if the code explicitly checks for them.

4. **Imports:** You MUST import from `{module_name}`.
5. **Output:** ONLY valid Python code. No markdown.
"""
        user_prompt = f"Code to test:\n```python\n{source_code}\n```"
        
        raw_response = self.llm.generate(system_prompt, user_prompt)
        
        code = raw_response
        if "```python" in code:
            code = code.split("```python")[1].split("```")[0].strip()
        elif "```" in code:
            code = code.split("```")[1].split("```")[0].strip()
            
        return code