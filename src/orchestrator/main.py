# src/orchestrator/main.py
import typer
from typing import List
from rich.panel import Panel
from orchestrator.cli import console
from orchestrator.core.workflow import WorkflowOrchestrator
from orchestrator.tools.file_manager import FileManager
import os

app = typer.Typer()

@app.command()
def generate(
    requirements: List[str] = typer.Argument(..., help="The requirements for the code to generate.")
):
    """Mode 1: Generate code from scratch."""
    prompt_text = " ".join(requirements)
    if prompt_text.lower().startswith("generate "): prompt_text = prompt_text[9:]

    console.print_header()
    console.console.print(f"[bold]Mode 1: AI Generation[/bold]")
    console.console.print(f"[bold]Requirement:[/bold] {prompt_text}\n")
    
    orchestrator = WorkflowOrchestrator()
    with console.console.status("[bold green]Running Pipeline...", spinner="dots"):
        context = orchestrator.run(prompt_text, mode="GENERATE")
    
    _display_final_results(context)

@app.command()
def validate(
    filepath: str = typer.Argument(..., help="Path to Python file to validate.")
):
    """Mode 2: Validate and improve existing code."""
    console.print_header()
    console.console.print(f"[bold]Mode 2: Validation[/bold]")
    console.console.print(f"[bold]Input File:[/bold] {filepath}\n")
    
    fm = FileManager()
    code = fm.read_file(filepath)
    
    # Extract filename (e.g., "bad_code.py")
    filename = os.path.basename(filepath)
    
    orchestrator = WorkflowOrchestrator()
    with console.console.status("[bold green]Running Full Validation Pipeline...", spinner="dots"):
        # Pass the file content to the orchestrator
        context = orchestrator.run(
            requirements="Validate and improve code", 
            mode="VALIDATE", 
            input_files={filename: code}
        )
        
    _display_final_results(context)

@app.command()
def complete(
    filepath: str = typer.Argument(..., help="Path to skeleton file."),
    requirements: List[str] = typer.Argument(None, help="Requirements for completion.")
):
    """Mode 3: Complete a code skeleton."""
    prompt_text = " ".join(requirements) if requirements else "Implement the logic."
    
    console.print_header()
    console.console.print(f"[bold]Mode 3: Hybrid Completion[/bold]")
    console.console.print(f"[bold]Input File:[/bold] {filepath}\n")
    
    fm = FileManager()
    code = fm.read_file(filepath)
    
    filename = os.path.basename(filepath)
    
    orchestrator = WorkflowOrchestrator()
    with console.console.status("[bold green]Running Full Completion Pipeline...", spinner="dots"):
        context = orchestrator.run(
            requirements=prompt_text, 
            mode="HYBRID", 
            input_files={filename: code}
        )
        
    _display_final_results(context)

def _display_final_results(context):
    """Helper to display the final report clearly."""
    
    # 1. Show Generated Code
    if context.source_code:
        for filename, code in context.source_code.items():
            console.display_code(filename, code)

    # 2. Show Review Report
    if hasattr(context, 'review_issues') and context.review_issues:
        full_report = "\n".join(context.review_issues)
        console.console.print(Panel(full_report, title="🔍 Review Report", border_style="yellow"))

    # 3. Final Status
    if context.current_step == "READY_TO_MERGE":
        console.print_success("🚀 STATUS: READY TO MERGE")
    else:
        console.print_error(f"Pipeline Halted: {context.error_message}")

if __name__ == "__main__":
    app()