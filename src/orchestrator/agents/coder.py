# src/orchestrator/agents/coder.py
import re
from ..agents.base import BaseAgent
from ..core.context import WorkflowContext
from ..llm.gemini_client import GeminiClient, LLMError

class CoderAgent(BaseAgent):
    def __init__(self):
        super().__init__(name="Coder Agent")
        self.llm = GeminiClient()

    def execute(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Starting in {context.mode} mode...")
        
        try:
            if context.mode == "GENERATE":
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
        except Exception as e:
            context.success = False
            context.error_message = f"[{self.name}] Error: {str(e)}"
            return context

    # --- MODE 1: GENERATE ---
    def _generate_code(self, context: WorkflowContext) -> WorkflowContext:
        system_prompt = """
You are an expert Python Developer. 
Output clean Python code only. 
DO NOT use Markdown formatting (no ```python blocks).
Structure your response strictly as:
FILENAME: <filename>.py
CODE:
<raw python code here>
"""
        user_prompt = f"Requirements: {context.requirements}"
        raw_response = self.llm.generate(system_prompt, user_prompt)
        
        filename, code = self._parse_response(raw_response)
        context.source_code[filename] = code
        context.current_step = "CODE_GENERATED"
        context.success = True
        print(f"[{self.name}] Generated {filename}")
        return context

    # --- MODE 2: VALIDATE ---
    def _validate_code(self, context: WorkflowContext) -> WorkflowContext:
        # In this mode, the user provides a file path in requirements (simplification)
        # OR we expect 'input_source_path' in context. Let's assume requirements contains the code for now, 
        # or we use the file path logic.
        
        # Let's assume context.input_source_path is set by CLI
        input_code = context.source_code.get("input_file.py") # Placeholder key
        
        system_prompt = """
You are a code reviewer. Improve the given code:
1. Add missing docstrings.
2. Fix style issues.
3. Optimize logic.
Output ONLY the improved code.
"""
        user_prompt = f"Code:\n```python\n{input_code}\n```"
        improved_code = self.llm.generate(system_prompt, user_prompt)
        
        context.source_code["improved_file.py"] = improved_code
        context.success = True
        return context

    # --- MODE 3: HYBRID ---
    def _hybrid_code(self, context: WorkflowContext) -> WorkflowContext:
        # User provides skeleton
        skeleton_code = context.source_code.get("input_file.py", "")
        
        system_prompt = """
You are a Python Developer. Complete the logic for the provided skeleton code.
Do not change function signatures. Implement the 'pass' blocks.
Output ONLY the completed code.
"""
        user_prompt = f"Skeleton:\n```python\n{skeleton_code}\n`\nRequirements: {context.requirements}"
        completed_code = self.llm.generate(system_prompt, user_prompt)
        
        context.source_code["completed_file.py"] = completed_code
        context.success = True
        return context

    # --- HELPER ---
    # --- HELPER ---
    def _parse_response(self, raw_response):
        filename = "main.py"
        code = raw_response
        
        # 1. Extract Filename
        filename_match = re.search(r"FILENAME:\s*(.*\.py)", raw_response)
        if filename_match:
            filename = filename_match.group(1).strip()

        # 2. Extract Code Block (Content after 'CODE:')
        code_match = re.search(r"CODE:\s*([\s\S]*)", raw_response)
        if code_match:
            code = code_match.group(1).strip()
        
        # 3. CLEAN MARKDOWN (Crucial Fix)
        # Sometimes LLMs wrap code in ```python ... ``` despite instructions
        if "```python" in code:
            code = code.split("```python")[1].split("```")[0].strip()
        elif "```" in code:
            # Fallback for generic backticks
            code = code.split("```")[1].split("```")[0].strip()
            
        return filename, code