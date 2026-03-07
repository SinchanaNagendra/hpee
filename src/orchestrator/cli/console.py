# src/orchestrator/cli/console.py
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.live import Live

# Initialize a global console
console = Console()

def print_header():
    console.clear()
    console.print(Panel.fit(
        "[bold cyan]AI Development Orchestrator[/bold cyan]\n[dim]Automating Software Engineering Workflow[/dim]",
        border_style="blue"
    ))

def print_error(message: str):
    console.print(f"\n[bold red]❌ ERROR:[/bold red] {message}")

def print_success(message: str):
    console.print(f"\n[bold green]✅ SUCCESS:[/bold green] {message}")

def display_code(filename: str, code: str):
    console.print(f"\n[bold]📄 Generated File: [cyan]{filename}[/cyan][/bold]")
    try:
        syntax = Syntax(code, "python", theme="monokai", line_numbers=True)
        console.print(syntax)
    except:
        console.print(code) # Fallback if syntax parsing fails

def display_test_results(results: dict):
    if results.get("passed"):
        console.print(Panel(f"[bold green]All Tests Passed[/bold green]\n{results['output']}", title="Test Results", border_style="green"))
    else:
        console.print(Panel(f"[bold red]Tests Failed[/bold red]\n{results['output']}", title="Test Results", border_style="red"))