from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

console = Console()

def print_header():
    console.clear()
    console.print(Panel.fit(
        "[bold cyan]AI Development Orchestrator[/bold cyan]\n[dim]Production Grade Pipeline[/dim]",
        border_style="blue"
    ))

def print_error(message: str):
    console.print(f"\n[bold red]❌ ERROR:[/bold red] {message}")

def print_success(message: str):
    console.print(f"\n[bold green]✅ SUCCESS:[/bold green] {message}")

def display_code(filename: str, code: str):
    console.print(f"\n[bold]📄 File:[/bold] [cyan]{filename}[/cyan]")
    try:
        syntax = Syntax(code, "python", theme="monokai", line_numbers=True, word_wrap=True)
        console.print(syntax)
    except:
        console.print(code) 

def display_metrics_table(metrics: dict):
    table = Table(title="📊 Pipeline Metrics Report", show_header=True, header_style="bold magenta", border_style="blue")
    table.add_column("Metric", style="cyan", width=20)
    table.add_column("Value", justify="right", style="green")
    table.add_column("Status", justify="center")
    
    # 1. Time
    total_time = metrics.get('total_time', 0)
    table.add_row("Execution Time", f"{total_time:.2f}s", "⏱️")
    
    # 2. Lines of Code
    loc = metrics.get('loc', 0)
    table.add_row("Lines of Code", str(loc), "📄")
    
    # 3. Pylint Score
    score = metrics.get('pylint_score', 0)
    if score >= 9.0:
        score_status = "✅"
    elif score >= 5.0:
        score_status = "🟡" # Yellow circle for acceptable
    else:
        score_status = "⚠️" # Warning for bad
    table.add_row("Pylint Score", f"{score:.1f}/10", score_status)
    
    # 4. Test Coverage
    coverage = metrics.get('coverage', 0)
    if coverage >= 80:
        cov_status = "✅"
    elif coverage > 0:
        cov_status = "🟡" # Partial coverage
    else:
        cov_status = "❌" # No coverage
    table.add_row("Test Coverage", f"{coverage}%", cov_status)
    
    # 5. Security
    sec = metrics.get('security_issues', 0)
    sec_status = "✅" if sec == 0 else "🚨"
    table.add_row("Security Warnings", str(sec), sec_status)
    
    # 6. Attempts
    attempts = metrics.get('attempts', 1)
    att_status = "✅" if attempts == 1 else "♻️"
    table.add_row("Auto-Fix Attempts", str(attempts), att_status)
    
    console.print(table)

def display_summary_report(context, total_time: float):
    status = "[bold green]READY TO MERGE[/bold green]" if context.success else "[bold red]FAILED[/bold red]"
    report_content = f"""
[bold]Final Status:[/bold] {status}
[bold]Output Directory:[/bold] output/
"""
    console.print(Panel(report_content, title="🚀 Final Report", border_style="green" if context.success else "red"))