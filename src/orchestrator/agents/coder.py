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
            if context.feedback_message:
                return self._fix_code(context)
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

    def _fix_code(self, context: WorkflowContext) -> WorkflowContext:
        print(f"[{self.name}] Attempting to fix code...")
        
        system_prompt = """
You are a Senior Python Developer. Fix the code based on feedback.
**RULES:**
1. Output ONLY the source code logic.
2. DO NOT include unit tests or 'if __name__ == "__main__' blocks.
3. DO NOT import 'unittest' or 'pytest'.
"""
        fixed_source_code = {}
        
        for filename, code in context.source_code.items():
            user_prompt = f"Current Code:\n{code}\n\nFeedback:\n{context.feedback_message}"
            fixed_code = self.llm.generate(system_prompt, user_prompt)
            
            if "```python" in fixed_code:
                fixed_code = fixed_code.split("```python")[1].split("```")[0].strip()
            fixed_source_code[filename] = fixed_code
            
        context.source_code = fixed_source_code
        context.feedback_message = ""
        context.current_step = "CODE_FIXED"
        context.success = True
        return context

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