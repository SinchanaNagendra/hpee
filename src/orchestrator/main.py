import typer
import os
from typing import List
from orchestrator.cli import console
from orchestrator.core.workflow import WorkflowOrchestrator
from orchestrator.tools.file_manager import FileManager

app = typer.Typer()

@app.command()
def generate(requirements: List[str] = typer.Argument(...)):
    """Mode 1: Generate code from scratch."""
    prompt_text = " ".join(requirements)
    console.print_header()
    console.console.print(f"[bold]Mode 1: AI Generation[/bold]")
    
    orchestrator = WorkflowOrchestrator()
    orchestrator.run(prompt_text, mode="GENERATE")

@app.command()
def validate(filepath: str = typer.Argument(...)):
    """Mode 2: Validate and improve existing code."""
    console.print_header()
    console.console.print(f"[bold]Mode 2: Validation[/bold]")
    
    fm = FileManager()
    code = fm.read_file(filepath)
    filename = os.path.basename(filepath)
    
    orchestrator = WorkflowOrchestrator()
    orchestrator.run("Validate code", mode="VALIDATE", input_files={filename: code})

@app.command()
def complete(filepath: str = typer.Argument(...), requirements: List[str] = typer.Argument(None)):
    """Mode 3: Complete a code skeleton."""
    prompt_text = " ".join(requirements) if requirements else "Implement logic."
    console.print_header()
    console.console.print(f"[bold]Mode 3: Hybrid[/bold]")
    
    fm = FileManager()
    code = fm.read_file(filepath)
    filename = os.path.basename(filepath)
    
    orchestrator = WorkflowOrchestrator()
    orchestrator.run(prompt_text, mode="HYBRID", input_files={filename: code})

if __name__ == "__main__":
    app()