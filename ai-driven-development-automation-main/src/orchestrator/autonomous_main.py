import os
from src.orchestrator.core.workflow import WorkflowOrchestrator
from src.orchestrator.core.context import FeedbackItem  # Fixes your undefined error
from src.orchestrator.tools.file_manager import FileManager


class AutonomousOptimizer(WorkflowOrchestrator):
    """
    A separate version of the agent that bypasses human input
    and uses test results to self-correct.
    """

    def _checkpoint_code(self, context) -> str:
        # Auto-approve unless there is a critical error in the context
        if context.error_message:
            return "reject"
        return "approve"

    def _checkpoint_tests(self, context) -> str:
        passed = context.test_results.get("passed", False)

        if passed:
            return "approve"

        # SELF-IMPROVEMENT LOGIC:
        # Instead of asking a human, we feed the error output back into the system.
        error_logs = context.test_results.get("output", "Unknown error")

        context.feedback_items.append(FeedbackItem(
            source="auto_optimizer",
            severity="critical",
            description=f"Automated Test Failure detected: {error_logs}",
            action="fix",
        ))

        print(f"--- [Self-Improvement] Found bug, triggering auto-fix cycle ---")
        return "reject"

    def _checkpoint_final(self, context) -> str:
        # Final gate: If it passes tests, we accept it autonomously
        return "approve" if context.test_results.get("passed") else "reject"


def run_autonomous_experiment(task_description: str):
    """
    Runs the agent in a loop until it either solves the 
    problem perfectly or hits the retry limit.
    """
    orchestrator = AutonomousOptimizer(output_dir="autonomous_output")

    print(f"🚀 Starting Autonomous Improvement Loop for: {task_description}")
    final_context = orchestrator.run(
        requirements=task_description, mode="GENERATE")

    if final_context.success:
        print("✅ Task achieved without human intervention.")
    else:
        print("❌ Task failed after maximum self-improvement attempts.")


if __name__ == "__main__":
    # Example: Run a task that usually requires human debugging
    run_autonomous_experiment(
        "Create a python script that calculates Fibonacci and writes it to a csv")
