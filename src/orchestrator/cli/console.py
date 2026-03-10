import difflib
from typing import List, Tuple

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

console = Console()


# ---------------------------------------------------------------------------
# Header / status helpers
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Code display
# ---------------------------------------------------------------------------

def display_code(filename: str, code: str):
    console.print(f"\n[bold]📄 File:[/bold] [cyan]{filename}[/cyan]")
    try:
        syntax = Syntax(code, "python", theme="monokai", line_numbers=True, word_wrap=True)
        console.print(syntax)
    except Exception:
        console.print(code)


# ---------------------------------------------------------------------------
# Diff display  (Phase 6 — Step 13)
# ---------------------------------------------------------------------------

def display_code_diff(old_code: str, new_code: str, filename: str, iteration: int = 0):
    """Show a color-coded unified diff between two code versions."""
    old_lines = old_code.splitlines(keepends=True)
    new_lines = new_code.splitlines(keepends=True)
    diff_lines = list(difflib.unified_diff(
        old_lines, new_lines,
        fromfile=f"{filename} (previous)",
        tofile=f"{filename} (current)",
    ))

    if not diff_lines:
        console.print(f"[dim]No changes in {filename}[/dim]")
        return

    title = f"Changes in {filename}"
    if iteration:
        title += f" — Iteration {iteration}"

    diff_text = Text()
    for line in diff_lines:
        line_str = line.rstrip("\n")
        if line_str.startswith("+++") or line_str.startswith("---"):
            diff_text.append(line_str + "\n", style="bold")
        elif line_str.startswith("@@"):
            diff_text.append(line_str + "\n", style="cyan")
        elif line_str.startswith("+"):
            diff_text.append(line_str + "\n", style="green")
        elif line_str.startswith("-"):
            diff_text.append(line_str + "\n", style="red")
        else:
            diff_text.append(line_str + "\n")

    console.print(Panel(diff_text, title=title, border_style="yellow"))


# ---------------------------------------------------------------------------
# Feedback items display  (Phase 6 — Step 14)
# ---------------------------------------------------------------------------

def _truncate_description(text: str, max_lines: int = 4) -> str:
    """Truncate long descriptions to max_lines for table readability."""
    lines = text.splitlines()
    if len(lines) <= max_lines:
        return text
    return "\n".join(lines[:max_lines]) + f"\n... ({len(lines) - max_lines} more lines)"


def display_feedback_items(items):
    """Display structured FeedbackItem list as a color-coded Rich Table."""
    if not items:
        return

    table = Table(
        title="📋 Feedback Items",
        show_header=True,
        header_style="bold magenta",
        border_style="blue",
        show_lines=True,
    )
    table.add_column("#", style="dim", width=3)
    table.add_column("Source", width=10)
    table.add_column("Severity", width=14)
    table.add_column("Location", width=22)
    table.add_column("What To Fix", min_width=30)
    table.add_column("Status", width=10, justify="center")

    severity_labels = {
        "critical": ("🔴 CRITICAL", "bold red"),
        "major":    ("🟡 MAJOR",    "yellow"),
        "minor":    ("🔵 MINOR",    "blue"),
        "suggestion": ("💡 SUGGESTION", "dim"),
    }

    for idx, item in enumerate(items, 1):
        label, style = severity_labels.get(item.severity, (item.severity.upper(), ""))
        status = "[green]✅ Fixed[/green]" if item.resolved else "[red]❌ Open[/red]"
        table.add_row(
            str(idx),
            item.source,
            f"[{style}]{label}[/{style}]",
            item.location or "—",
            _truncate_description(item.description),
            status,
        )

    console.print(table)


# ---------------------------------------------------------------------------
# Guardrail warnings display
# ---------------------------------------------------------------------------

def display_guardrail_warnings(warnings: List[str]):
    """Show guardrail warnings in a highlighted panel."""
    if not warnings:
        return
    content = "\n".join(f"⚠️  {w}" for w in warnings)
    console.print(Panel(content, title="🛡️ Guardrail Warnings", border_style="red"))


# ---------------------------------------------------------------------------
# Human-in-the-loop prompt  (Phase 6 — Step 15)
# ---------------------------------------------------------------------------

def prompt_human_action(
    stage_name: str,
    allow_edit: bool = True,
    allow_skip: bool = False,
) -> Tuple[str, str]:
    """Prompt the human for a decision at a checkpoint.

    Returns:
        (action, feedback_text) where action is one of:
        "approve", "reject", "edit", "skip"
    """
    options = "\\[a]pprove / \\[r]eject"
    valid = {"a", "approve", "r", "reject"}
    if allow_edit:
        options += " / \\[e]dit"
        valid.update({"e", "edit"})
    if allow_skip:
        options += " / \\[s]kip"
        valid.update({"s", "skip"})

    console.print()
    while True:
        choice = console.input(
            f"[bold yellow]{stage_name} — {options}:[/bold yellow] "
        ).lower().strip()
        if choice in valid:
            break
        console.print(f"[red]Invalid choice. Please enter one of: {options}[/red]")

    action_map = {"a": "approve", "r": "reject", "e": "edit", "s": "skip"}
    action = action_map.get(choice, choice)

    feedback_text = ""
    if action == "reject":
        feedback_text = console.input("[bold yellow]Enter feedback for the Coder Agent:[/bold yellow] ").strip()
    elif action == "edit":
        feedback_text = console.input("[bold yellow]Paste corrected code (or file path to read from):[/bold yellow] ").strip()

    return action, feedback_text


# ---------------------------------------------------------------------------
# Multi-line code input helper
# ---------------------------------------------------------------------------

def collect_multiline_code() -> str:
    """Collect multi‑line code from the user until they type END on its own line."""
    console.print("[dim]Paste your code below. Type END on its own line when done:[/dim]")
    lines = []
    while True:
        line = console.input("")
        if line.strip() == "END":
            break
        lines.append(line)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Metrics table (existing, preserved)
# ---------------------------------------------------------------------------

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
        score_status = "🟡"
    else:
        score_status = "⚠️"
    table.add_row("Pylint Score", f"{score:.1f}/10", score_status)

    # 4. Test Coverage
    coverage = metrics.get('coverage', 0)
    if coverage >= 80:
        cov_status = "✅"
    elif coverage > 0:
        cov_status = "🟡"
    else:
        cov_status = "❌"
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