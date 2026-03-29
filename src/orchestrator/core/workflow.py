import os
import shutil
import time

from rich.panel import Panel
from rich.syntax import Syntax

from .context import FeedbackItem, WorkflowContext
from ..agents.coder import CoderAgent
from ..agents.tester import TesterAgent
from ..agents.reviewer import ReviewerAgent
from ..agents.validator import ValidatorAgent
from ..tools.file_manager import FileManager
from ..cli.console import (
    console,
    collect_multiline_code,
    display_code,
    display_code_diff,
    display_feedback_items,
    display_guardrail_warnings,
    display_metrics_table,
    prompt_human_action,
)


class WorkflowOrchestrator:
    def __init__(self, output_dir: str = "output"):
        self.coder = CoderAgent()
        self.tester = TesterAgent()
        self.reviewer = ReviewerAgent()
        self.validator = ValidatorAgent()
        self.file_manager = FileManager()
        self.output_dir = output_dir

    # ==================================================================
    # CHECKPOINT 1 — Code Review (approve / reject / edit)
    # ==================================================================

    def _checkpoint_code(self, context: WorkflowContext) -> str:
        """Human reviews generated/fixed code.

        Returns: "approve", "reject", or "edit".
        """
        console.print(Panel(
            f"[bold]Checkpoint 1: Code Review  (Attempt {context.retry_count + 1}/{context.max_retries + 1})[/bold]",
            expand=False,
            border_style="yellow",
        ))

        # Show diff if this is an iteration (not the first generation)
        previous = context.previous_code()
        if previous:
            for filename, code in context.source_code.items():
                old = previous.get(filename, "")
                if old:
                    display_code_diff(old, code, filename, iteration=context.retry_count + 1)
                else:
                    display_code(filename, code)
        else:
            for filename, code in context.source_code.items():
                display_code(filename, code)

        # Show guardrail warnings (if any)
        if context.guardrail_warnings:
            display_guardrail_warnings(context.guardrail_warnings)

        # Show pending feedback items (so the human knows what was addressed)
        resolved = [f for f in context.feedback_items if f.resolved]
        if resolved:
            console.print(f"\n[dim]({len(resolved)} feedback items marked resolved this iteration)[/dim]")

        action, feedback_text = prompt_human_action("Code Review", allow_edit=True)

        # Audit log
        context.add_human_action("CODE_REVIEW", action, feedback_text)

        if action == "reject" and feedback_text:
            context.feedback_items.append(FeedbackItem(
                source="human",
                severity="major",
                description=feedback_text,
                action="fix",
            ))

        if action == "edit":
            self._handle_human_edit(context, feedback_text)
            return "edit"

        return action

    # ==================================================================
    # CHECKPOINT 2 — Test Results (approve / reject / skip)
    # ==================================================================

    def _checkpoint_tests(self, context: WorkflowContext) -> str:
        """Human reviews test results.

        Returns: "approve", "reject", "edit", or "skip".
        """
        console.print(Panel(
            f"[bold]Checkpoint 2: Test Results  (Attempt {context.retry_count + 1}/{context.max_retries + 1})[/bold]",
            expand=False,
            border_style="yellow",
        ))

        # Display test pass/fail status
        passed = context.test_results.get("passed", False)
        coverage = context.test_results.get("coverage", 0)
        status = "[bold green]PASSED[/bold green]" if passed else "[bold red]FAILED[/bold red]"
        console.print(f"\nTests: {status}   |   Coverage: {coverage}%")

        # Show test output
        test_output = context.test_results.get("output", "")
        if test_output:
            border = "green" if passed else "red"
            console.print(Panel(test_output, title="Test Output", border_style=border))

        # Tip for the user
        console.print(
            "\n[dim]\U0001f4a1 Tip: \\[e]dit to paste your own test code, "
            "\\[r]eject to ask AI to rewrite tests, "
            "\\[s]kip to proceed without tests[/dim]"
        )

        action, feedback_text = prompt_human_action(
            "Test Results",
            allow_edit=True,
            allow_skip=True,
        )

        context.add_human_action("TEST_REVIEW", action, feedback_text)

        if action == "reject" and feedback_text:
            context.feedback_items.append(FeedbackItem(
                source="human",
                severity="critical",
                description=f"Tests rejected: {feedback_text}",
                action="fix",
            ))

        if action == "edit":
            self._handle_human_test_edit(context, feedback_text)

        return action

    # ==================================================================
    # CHECKPOINT 3 — Final Review (approve / reject / edit)
    # ==================================================================

    def _checkpoint_final(self, context: WorkflowContext) -> str:
        """Human performs final quality gate.

        Returns: "approve", "reject", or "edit".
        """
        console.print(Panel(
            f"[bold]Checkpoint 3: Final Review  (Attempt {context.retry_count + 1}/{context.max_retries + 1})[/bold]",
            expand=False,
            border_style="yellow",
        ))

        # 1. Metrics
        display_metrics_table(context.metrics)

        # 2. Test output if failed
        if not context.test_results.get("passed"):
            console.print(Panel(
                context.test_results.get("output", ""),
                title="Test Failures",
                border_style="red",
            ))

        # 3. Code review report
        if context.review_issues:
            full_report = "\n".join(context.review_issues)
            console.print(Panel(full_report, title="Code Review Report", border_style="blue"))

        # 4. Aggregated feedback items
        unresolved = context.unresolved_feedback()
        if unresolved:
            display_feedback_items(unresolved)

        action, feedback_text = prompt_human_action("Final Review", allow_edit=True)

        context.add_human_action("FINAL_REVIEW", action, feedback_text)

        if action == "reject" and feedback_text:
            # Build structured feedback from the human's note + automated issues
            msg = "User rejected final review."
            if not context.test_results.get("passed"):
                msg += " Tests failed."
            if context.metrics.get("coverage", 0) < 80:
                msg += f" Coverage too low ({context.metrics['coverage']}%)."
            if context.metrics.get("pylint_score", 0) < 8:
                msg += f" Pylint score too low ({context.metrics['pylint_score']})."
            msg += f" User note: {feedback_text}"
            context.feedback_items.append(FeedbackItem(
                source="human",
                severity="major",
                description=msg,
                action="fix",
            ))

        if action == "edit":
            self._handle_human_edit(context, feedback_text)
            return "edit"

        return action

    # ==================================================================
    # Human test-edit helper
    # ==================================================================

    def _handle_human_test_edit(self, context: WorkflowContext, text: str):
        """Let the user paste or provide test code, write it, and re-run pytest."""
        # Determine test filename from first source file
        filenames = list(context.source_code.keys())
        test_filename = f"test_{filenames[0]}" if filenames else "test_main.py"

        new_test_code = ""
        if text and os.path.isfile(text):
            with open(text, "r", encoding="utf-8") as f:
                new_test_code = f.read()
            console.print(f"[green]Read test code from {text}[/green]")
        elif text and len(text) > 20:
            new_test_code = text
        else:
            console.print(f"\n[bold]Editing: [cyan]{test_filename}[/cyan][/bold]")
            new_test_code = collect_multiline_code()

        if new_test_code.strip():
            self.file_manager.write_file(test_filename, new_test_code, directory=self.output_dir)
            console.print(f"[green]\u2705 Test file {test_filename} updated.[/green]")

            # Re-run pytest with the new tests
            console.print("[bold green]Re-running pytest with your tests...[/bold green]")
            from ..tools.python_runner import PythonRunner
            runner = PythonRunner()
            success, output, coverage = runner.run_pytest(self.output_dir)
            context.test_results = {
                "passed": success,
                "output": output,
                "coverage": coverage,
            }
            result_str = "[bold green]PASSED[/bold green]" if success else "[bold red]FAILED[/bold red]"
            console.print(f"Re-run result: {result_str}")

    # ==================================================================
    # Human edit helper
    # ==================================================================

    def _handle_human_edit(self, context: WorkflowContext, text: str):
        """Process a human 'edit' action — either inline code or a file path."""
        # Determine target filename
        filenames = list(context.source_code.keys())
        if len(filenames) == 1:
            target = filenames[0]
        else:
            console.print(f"Available files: {', '.join(filenames)}")
            target = console.input("[bold yellow]Which file to edit?[/bold yellow] ").strip()
            if target not in filenames:
                console.print(f"[red]Unknown file '{target}', defaulting to {filenames[0]}[/red]")
                target = filenames[0]

        # The text could be a file path or the user needs to paste code
        new_code = ""
        if text and os.path.isfile(text):
            with open(text, "r", encoding="utf-8") as f:
                new_code = f.read()
            console.print(f"[green]Read code from {text}[/green]")
        elif text and len(text) > 20:
            # Treat as inline code
            new_code = text
        else:
            console.print(f"\n[bold]Editing: [cyan]{target}[/cyan][/bold]")
            new_code = collect_multiline_code()

        if new_code.strip():
            CoderAgent.apply_human_edit(context, target, new_code)
            console.print(f"[green]✅ Code for {target} updated with your edit.[/green]")

    # ==================================================================
    # MAIN WORKFLOW LOOP
    # ==================================================================

    def run(self, requirements: str, mode: str = "GENERATE", input_files: dict = None):
        start_time = time.time()

        # Setup output directory
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)
        os.makedirs(self.output_dir, exist_ok=True)

        context = WorkflowContext(requirements=requirements, mode=mode)
        if input_files:
            context.source_code = input_files

        while context.retry_count <= context.max_retries:

            # ── A. CODER AGENT ─────────────────────────────────────
            context.stage = "CODING"
            agent_start = time.time()
            with console.status("[bold green]Coder Agent working...[/bold green]", spinner="dots"):
                context = self.coder.execute(context)
            context.metrics['coder_time'] = time.time() - agent_start

            if not context.success:
                console.print(f"\n[bold red]Coder Agent failed: {context.error_message}[/bold red]")
                return context

            # ── B. CHECKPOINT 1 — Code Review ──────────────────────
            code_decision = self._checkpoint_code(context)
            if code_decision == "reject":
                context.retry_count += 1
                console.print("\n[bold blue]↩ Looping back to Coder Agent with feedback...[/bold blue]\n")
                continue
            # "edit" falls through — code was replaced inline, proceed to testing
            # "approve" falls through — proceed to testing

            # Save approved/edited code to output directory
            for filename, code in context.source_code.items():
                self.file_manager.write_file(filename, code, directory=self.output_dir)

            # ── C. TESTER AGENT ─────────────────────────────────────
            context.stage = "TESTING"
            agent_start = time.time()
            with console.status("[bold green]Tester Agent running pytest...[/bold green]", spinner="runner"):
                context = self.tester.execute(context)
            context.metrics['tester_time'] = time.time() - agent_start

            if not context.success:
                console.print(f"\n[bold red]Tester Agent failed: {context.error_message}[/bold red]")
                return context

            # ── D. CHECKPOINT 2 — Test Results ─────────────────────
            test_decision = self._checkpoint_tests(context)
            if test_decision == "reject":
                context.retry_count += 1
                console.print("\n[bold blue]↩ Looping back to Coder Agent to fix test issues...[/bold blue]\n")
                continue
            if test_decision == "edit":
                # Tests were re-run after edit; fall through to reviewer
                pass
            if test_decision == "skip":
                console.print("\n[yellow]⚠ Tests skipped by human — proceeding with warning.[/yellow]\n")

            # ── E. REVIEWER AGENT ──────────────────────────────────
            context.stage = "REVIEWING"
            agent_start = time.time()
            with console.status("[bold green]Reviewer Agent analyzing...[/bold green]", spinner="dots"):
                context = self.reviewer.execute(context)
            context.metrics['reviewer_time'] = time.time() - agent_start

            if not context.success:
                return context

            # ── F. VALIDATOR AGENT ─────────────────────────────────
            context.stage = "VALIDATING"
            agent_start = time.time()
            with console.status("[bold green]Validator Agent checking...[/bold green]", spinner="toggle10"):
                context = self.validator.execute(context)
            context.metrics['validator_time'] = time.time() - agent_start

            # Aggregate metrics for display
            context.metrics['total_time'] = time.time() - start_time
            context.metrics['attempts'] = context.retry_count + 1
            context.metrics['coverage'] = context.test_results.get('coverage', 0)

            # ── G. CHECKPOINT 3 — Final Review ─────────────────────
            final_decision = self._checkpoint_final(context)

            if final_decision == "approve" or final_decision == "edit":
                # If "edit", code was already replaced inline; save it
                if final_decision == "edit":
                    for filename, code in context.source_code.items():
                        self.file_manager.write_file(filename, code, directory=self.output_dir)

                context.stage = "COMPLETE"
                console.clear()
                console.print("[bold green]🚀 PIPELINE COMPLETE[/bold green]\n")

                # Display final code
                for filename, code in context.source_code.items():
                    console.print(Panel(f"Final Output: {filename}", border_style="green"))
                    syntax = Syntax(code, "python", theme="monokai", line_numbers=True)
                    console.print(syntax)

                console.print(Panel("[bold green]STATUS: READY TO MERGE[/bold green]", border_style="green"))
                context.success = True
                return context
            else:
                # Rejected — loop back to coder
                console.print(f"\n[bold blue]♻️  Auto-Fix Triggered (Attempt {context.retry_count + 1})[/bold blue]")
                context.retry_count += 1

        # Exhausted retries
        context.stage = "REJECTED"
        console.print("\n[bold red]❌ MAX RETRIES REACHED.[/bold red]")
        return context