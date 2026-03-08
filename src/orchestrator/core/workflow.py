# src/orchestrator/core/workflow.py
import os
import shutil
from .context import WorkflowContext
from ..agents.coder import CoderAgent
from ..agents.tester import TesterAgent
from ..agents.reviewer import ReviewerAgent
from ..agents.validator import ValidatorAgent
from ..tools.file_manager import FileManager

class WorkflowOrchestrator:
    def __init__(self, output_dir: str = "output"):
        # Initialize ALL agents here
        self.coder = CoderAgent()
        self.tester = TesterAgent()
        self.reviewer = ReviewerAgent()
        self.validator = ValidatorAgent()
        self.file_manager = FileManager()
        self.output_dir = output_dir

    def run(self, requirements: str, mode: str = "GENERATE", input_files: dict = None):
        # 1. Clean Workspace (Only if generating new code from scratch)
        if mode == "GENERATE":
            if os.path.exists(self.output_dir):
                shutil.rmtree(self.output_dir)
            os.makedirs(self.output_dir, exist_ok=True)
        
        # 2. Initialize Context
        context = WorkflowContext(requirements=requirements, mode=mode)
        
        # If we have input files (Mode 2/3), load them into context
        if input_files:
            context.source_code = input_files
        
        # 3. Run Pipeline
        
        # Coder
        context = self.coder.execute(context)
        if not context.success: return context

        # Save Code (Overwrite existing or create new)
        for filename, code in context.source_code.items():
            self.file_manager.write_file(filename, code, directory=self.output_dir)

        # Tester
        context = self.tester.execute(context)
        if not context.success: return context
        
        # Reviewer
        context = self.reviewer.execute(context)
        if not context.success: return context
        
        # Validator
        context = self.validator.execute(context)
        
        return context