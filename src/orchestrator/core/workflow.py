import os
import shutil
import time
from .context import WorkflowContext
from ..agents.coder import CoderAgent
from ..agents.tester import TesterAgent
from ..agents.reviewer import ReviewerAgent
from ..agents.validator import ValidatorAgent
from ..tools.file_manager import FileManager
from ..cli.console import console, display_metrics_table
from rich.panel import Panel
from rich.syntax import Syntax

class WorkflowOrchestrator:
    def __init__(self, output_dir: str = "output"):
        self.coder = CoderAgent()
        self.tester = TesterAgent()
        self.reviewer = ReviewerAgent()
        self.validator = ValidatorAgent()
        self.file_manager = FileManager()
        self.output_dir = output_dir

    def _ask_human_approval_code(self, context: WorkflowContext) -> bool:
        """Checkpoint 1: Approve Source Code"""
        console.print(Panel(f"Checkpoint 1: Code Review (Attempt {context.retry_count + 1})", expand=False, border_style="yellow"))
        
        for filename, code in context.source_code.items():
            console.print(f"\n[bold]📄 File: [cyan]{filename}[/cyan][/bold]")
            syntax = Syntax(code, "python", theme="monokai", line_numbers=True, word_wrap=True)
            console.print(syntax)
        
        console.print()
        choice = console.input("[bold yellow]Approve generated code? (y/n):[/bold yellow] ").lower().strip()
        
        if choice == 'y':
            return True
        else:
            feedback = console.input("[bold yellow]Enter feedback for Coder:[/bold yellow] ")
            if feedback:
                context.feedback_message = f"User requested changes: {feedback}"
            return False

    def _ask_human_approval_metrics(self, context: WorkflowContext) -> bool:
        """Checkpoint 2: Approve Quality Metrics"""
        console.print(Panel(f"Checkpoint 2: Quality Validation (Attempt {context.retry_count + 1})", expand=False, border_style="yellow"))
        
        # 1. Display Metrics Table
        display_metrics_table(context.metrics)
        
        # 2. Show Test Output (if failed)
        if not context.test_results.get("passed"):
            console.print(Panel(context.test_results.get('output'), title="Test Failures", border_style="red"))
        
        # 3. Show Review Report
        if context.review_issues:
            full_report = "\n".join(context.review_issues)
            console.print(Panel(full_report, title="Code Review Report", border_style="blue"))

        console.print()
        choice = console.input("[bold yellow]Approve quality metrics and tests? (y/n):[/bold yellow] ").lower().strip()
        
        if choice == 'y':
            return True
        else:
            feedback = console.input("[bold yellow]Why reject? (Enter feedback for Auto-Fix):[/bold yellow] ")
            # Generate feedback message based on current state
            msg = "User rejected quality metrics."
            if not context.test_results.get("passed"):
                msg += " Tests failed."
            if context.metrics.get('coverage', 0) < 80:
                msg += f" Coverage too low ({context.metrics['coverage']}%)."
            if context.metrics.get('pylint_score', 0) < 8:
                msg += f" Pylint score too low ({context.metrics['pylint_score']})."
            
            context.feedback_message = msg + f" User note: {feedback}"
            return False

    def run(self, requirements: str, mode: str = "GENERATE", input_files: dict = None):
        start_time = time.time()
        
        # Setup
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        
        context = WorkflowContext(requirements=requirements, mode=mode)
        if input_files:
            context.source_code = input_files

        if not hasattr(context, 'metrics'):
            context.metrics = {}

        while context.retry_count <= context.max_retries:
            
            # --- A. CODER AGENT ---
            agent_start = time.time()
            with console.status("[bold green]Coder Agent working...[/bold green]", spinner="dots"):
                context = self.coder.execute(context)
            context.metrics['coder_time'] = time.time() - agent_start
            
            if not context.success: 
                console.print("[red]Coder Agent Failed.[/red]")
                return context

            # --- B. HUMAN CHECKPOINT 1 (Code) ---
            approved = self._ask_human_approval_code(context)
            if not approved:
                context.retry_count += 1
                console.print("\n[bold blue]Looping back for code improvements...[/bold blue]\n")
                continue 

            # Save Code
            for filename, code in context.source_code.items():
                self.file_manager.write_file(filename, code, directory=self.output_dir)

            # --- C. TESTER AGENT ---
            agent_start = time.time()
            with console.status("[bold green]Tester Agent running pytest...[/bold green]", spinner="runner"):
                context = self.tester.execute(context)
            context.metrics['tester_time'] = time.time() - agent_start
            
            if not context.success: return context
            
            # --- D. REVIEWER AGENT ---
            agent_start = time.time()
            with console.status("[bold green]Reviewer Agent analyzing...[/bold green]", spinner="dots"):
                context = self.reviewer.execute(context)
            context.metrics['reviewer_time'] = time.time() - agent_start
            
            if not context.success: return context
            
            # --- E. VALIDATOR AGENT ---
            agent_start = time.time()
            with console.status("[bold green]Validator Agent checking...[/bold green]", spinner="toggle10"):
                context = self.validator.execute(context)
            context.metrics['validator_time'] = time.time() - agent_start

            # Aggregate Metrics for Display
            context.metrics['total_time'] = time.time() - start_time
            context.metrics['attempts'] = context.retry_count + 1
            context.metrics['coverage'] = context.test_results.get('coverage', 0)
            
            # --- F. HUMAN CHECKPOINT 2 (Metrics) ---
            # This replaces the automatic "if success" logic.
            # The human now acts as the final validator.
            
            approved_metrics = self._ask_human_approval_metrics(context)
            
            if approved_metrics:
                console.clear()
                console.print("[bold green]🚀 PIPELINE COMPLETE[/bold green]\n")
                
                # Display Final Code
                for filename, code in context.source_code.items():
                    console.print(Panel(f"Final Output: {filename}", border_style="green"))
                    syntax = Syntax(code, "python", theme="monokai", line_numbers=True)
                    console.print(syntax)
                
                console.print(Panel(f"[bold green]STATUS: READY TO MERGE[/bold green]", border_style="green"))
                return context
            else:
                # Human rejected the metrics (e.g., tests failed, or low coverage)
                console.print(f"\n[bold blue]♻️ Auto-Fix Triggered (Attempt {context.retry_count + 1})[/bold blue]")
                context.retry_count += 1
        
        console.print("\n[bold red]❌ MAX RETRIES REACHED.[/bold red]")
        return context