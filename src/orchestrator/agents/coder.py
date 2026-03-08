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
You are a Senior Python Software Engineer.
Your task is to generate production-grade code.

**STRICT RULES:**
1. **Type Hints:** All functions MUST have argument and return type hints.
2. **Docstrings:** All functions MUST have a docstring (Args, Returns, Raises).
3. **Structure:** Output strictly as:
FILENAME: <filename>.py
CODE:
<code>
4. **No Markdown:** Do not use ```python blocks.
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
        new_source_code = {}
        
        for filename, code in context.source_code.items():
            print(f"[{self.name}] Validating {filename}...")
            
            system_prompt = """
You are a Senior Code Auditor. Improve the given code to meet production standards.

**STRICT IMPROVEMENT RULES:**
1. **Add Type Hints:** If missing, add them.
2. **Add Docstrings:** If missing, add them.
3. **Refactor:** Improve naming and logic if necessary.
4. **No Markdown:** Output ONLY the improved Python code.
"""
            user_prompt = f"Code:\n```python\n{code}\n```"
            improved_code = self.llm.generate(system_prompt, user_prompt)
            
            if "```python" in improved_code:
                improved_code = improved_code.split("```python")[1].split("```")[0].strip()
            
            new_source_code[filename] = improved_code
            
        context.source_code = new_source_code
        context.current_step = "CODE_GENERATED"
        context.success = True
        return context

    # --- MODE 3: HYBRID ---
    def _hybrid_code(self, context: WorkflowContext) -> WorkflowContext:
        new_source_code = {}
        
        for filename, code in context.source_code.items():
            print(f"[{self.name}] Completing {filename}...")
            
            system_prompt = """
You are a Senior Python Developer. 
Complete the logic for the provided skeleton code.

**STRICT RULES:**
1. **Logic:** Implement all 'pass' blocks.
2. **Type Hints:** Add type hints to all arguments and return values.
3. **Docstrings:** Add a docstring explaining the logic.
4. **No Markdown:** Output ONLY the completed Python code.
"""
            user_prompt = f"Skeleton:\n```python\n{code}\n`\nRequirements: {context.requirements}"
            completed_code = self.llm.generate(system_prompt, user_prompt)
            
            if "```python" in completed_code:
                completed_code = completed_code.split("```python")[1].split("```")[0].strip()
                
            new_source_code[filename] = completed_code
            
        context.source_code = new_source_code
        context.current_step = "CODE_GENERATED"
        context.success = True
        return context

    # --- HELPER ---
    def _parse_response(self, raw_response):
        filename = "main.py"
        code = raw_response
        
        filename_match = re.search(r"FILENAME:\s*(.*\.py)", raw_response)
        if filename_match:
            filename = filename_match.group(1).strip()
            
        code_match = re.search(r"CODE:\s*([\s\S]*)", raw_response)
        if code_match:
            code = code_match.group(1).strip()
        
        # Final cleaning safety net
        if "```python" in code:
            code = code.split("```python")[1].split("```")[0].strip()
            
        return filename, code