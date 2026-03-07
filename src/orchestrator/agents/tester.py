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

            # 1. Generate Tests for each file in context
            for filename, code in context.source_code.items():
                # Pass the filename to the generator!
                test_code = self._generate_tests(code, filename)
                test_filename = f"test_{filename}"
                
                # 2. Save Test File
                path = self.file_manager.write_file(test_filename, test_code, directory="output")
                print(f"[{self.name}] Generated test file: {path}")

            # 3. Run Tests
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
You are a QA Engineer. Write comprehensive pytest unit tests for the provided code.

CRITICAL IMPORT RULE:
The code is located in a file named '{source_filename}'.
You MUST import the functions using: 'from {module_name} import function_name'.

TESTING STRATEGY (IMPORTANT):
1. **Ground Truth:** If the function implements a standard algorithm (reversing, sorting, math, statistics), DO NOT manually calculate the expected result.
   - Instead, write Python code inside the test to calculate the expected result using Python's standard library.
   - Example for reversal: `expected = my_string[::-1]; assert func(my_string) == expected`
   - Example for math: `expected = a + b; assert add(a, b) == expected`
   - This allows you to test complex inputs (special characters, large numbers) without making mistakes.

2. **Complex Inputs:** Test with edge cases, special characters, and random data. Use the ground truth logic to verify them.

3. **Custom Logic:** If the logic is unique business logic (not a standard algorithm), use your best judgment for expected values.

4. Output ONLY valid Python code.
"""
        user_prompt = f"Code to test (from file {source_filename}):\n```python\n{source_code}\n```"
        
        raw_response = self.llm.generate(system_prompt, user_prompt)
        
        # Clean up potential markdown backticks
        code = raw_response
        if "```python" in code:
            code = code.split("```python")[1].split("```")[0].strip()
        elif "```" in code:
            code = code.split("```")[1].split("```")[0].strip()
            
        return code