# src/orchestrator/main.py
import typer
from typing import List
from rich.panel import Panel
from orchestrator.cli import console
from orchestrator.core.workflow import WorkflowOrchestrator
from orchestrator.tools.file_manager import FileManager
from orchestrator.core.context import WorkflowContext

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
    
    # Run the pipeline silently (logs are handled inside agents, but we show a spinner)
    with console.console.status("[bold green]Running Pipeline...", spinner="dots") as status:
        context = orchestrator.run(prompt_text, mode="GENERATE")
    
    # --- DISPLAY RESULTS ONLY ONCE ---
    _display_final_results(context)

@app.command()
def validate(
    filepath: str = typer.Argument(..., help="Path to Python file to validate.")
):
    """Mode 2: Validate and improve existing code."""
    console.print_header()
    console.console.print(f"[bold]Mode 2: Validation[/bold]")
    
    fm = FileManager()
    code = fm.read_file(filepath)
    
    orchestrator = WorkflowOrchestrator()
    context = WorkflowContext(requirements="Validate and improve code", mode="VALIDATE")
    context.source_code["input_file.py"] = code
    
    with console.console.status("[bold green]Validating..."):
        context = orchestrator.coder.execute(context)
        
    if context.success:
        console.print_success("Code Validated/Improved")
        for name, code in context.source_code.items():
            console.display_code(name, code)
    else:
        console.print_error(context.error_message)

@app.command()
def complete(
    filepath: str = typer.Argument(..., help="Path to skeleton file."),
    requirements: List[str] = typer.Argument(None, help="Requirements for completion.")
):
    """Mode 3: Complete a code skeleton."""
    prompt_text = " ".join(requirements) if requirements else "Implement the logic."
    
    console.print_header()
    console.console.print(f"[bold]Mode 3: Hybrid Completion[/bold]")
    
    fm = FileManager()
    code = fm.read_file(filepath)
    
    orchestrator = WorkflowOrchestrator()
    context = WorkflowContext(requirements=prompt_text, mode="HYBRID")
    context.source_code["input_file.py"] = code
    
    with console.console.status("[bold green]Completing Code..."):
        context = orchestrator.coder.execute(context)
        
    if context.success:
        console.print_success("Skeleton Completed")
        for name, code in context.source_code.items():
            console.display_code(name, code)

def _display_final_results(context):
    """Helper to display the final report clearly."""
    
    # 1. Show Generated Code
    if context.source_code:
        for filename, code in context.source_code.items():
            console.display_code(filename, code)

    # 2. Show Review Report
    if hasattr(context, 'review_issues') and context.review_issues:
        # Join all issues into one string for the panel
        full_report = "\n".join(context.review_issues)
        console.console.print(Panel(full_report, title="🔍 Review Report", border_style="yellow"))

    # 3. Final Status
    if context.current_step == "READY_TO_MERGE":
        console.print_success("🚀 STATUS: READY TO MERGE")
    else:
        # If failed, show the specific error message
        console.print_error(f"Pipeline Halted: {context.error_message}")

if __name__ == "__main__":
    app()