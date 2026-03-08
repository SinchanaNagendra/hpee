import os
import shutil
import time
from .context import WorkflowContext
from ..agents.coder import CoderAgent
from ..agents.tester import TesterAgent
from ..agents.reviewer import ReviewerAgent
from ..agents.validator import ValidatorAgent
from ..tools.file_manager import FileManager
from ..cli.console import console, display_metrics_table, display_summary_report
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

    def _ask_human_approval(self, context: WorkflowContext) -> bool:
        console.print(Panel(f"Stage: Code Review (Attempt {context.retry_count + 1})", expand=False, border_style="yellow"))
        
        for filename, code in context.source_code.items():
            console.print(f"\n[bold]📄 File: [cyan]{filename}[/cyan][/bold]")
            # Use Syntax highlighting
            syntax = Syntax(code, "python", theme="monokai", line_numbers=True, word_wrap=True)
            console.print(syntax)
        
        console.print() # Spacer
        choice = console.input("[bold yellow]Approve code? (y/n):[/bold yellow] ").lower().strip()
        
        if choice == 'y':
            return True
        else:
            feedback = console.input("[bold yellow]Enter feedback (or Enter to skip):[/bold yellow] ")
            if feedback:
                context.feedback_message = f"User requested changes: {feedback}"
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

        # Initialize Metrics Dictionary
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

            # --- B. HUMAN CHECKPOINT ---
            approved = self._ask_human_approval(context)
            if not approved:
                context.retry_count += 1
                console.print("\n[bold blue]Looping back for improvements...[/bold blue]\n")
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
            
            # --- F. DECISION POINT ---
            if context.success:
                console.clear() # Clear screen for final report
                console.print("[bold green]🚀 PIPELINE COMPLETE[/bold green]\n")
                
                # Aggregate Metrics for Display
                # 1. Total Time
                context.metrics['total_time'] = time.time() - start_time
                
                # 2. Attempts
                context.metrics['attempts'] = context.retry_count + 1
                
                # 3. Coverage (Pulled from Tester results)
                if 'coverage' in context.test_results:
                    context.metrics['coverage'] = context.test_results['coverage']
                else:
                    context.metrics['coverage'] = 0
                
                # Display Metrics Table
                display_metrics_table(context.metrics)
                
                # Display Code again for reference
                for filename, code in context.source_code.items():
                    console.print(Panel(f"Final Output: {filename}", border_style="green"))
                    syntax = Syntax(code, "python", theme="monokai", line_numbers=True)
                    console.print(syntax)
                
                # Display Summary
                display_summary_report(context, context.metrics['total_time'])
                return context
            else:
                console.print(f"\n[bold red]❌ Validation Failed.[/bold red]")
                # Print the actual reason for failure
                if context.feedback_message:
                    console.print(Panel(context.feedback_message, title="Failure Reason", border_style="red"))
                
                console.print(f"[bold blue]♻️ Auto-Fix Triggered (Attempt {context.retry_count + 1})[/bold blue]")
                context.retry_count += 1
        
        console.print("\n[bold red]❌ MAX RETRIES REACHED.[/bold red]")
        return context