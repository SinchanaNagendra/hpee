import asyncio
import os
# Change 'WorkflowOrchestrator' to 'ZenithOrchestrator'
from orchestrator.core.workflow import ZenithOrchestrator
from rich.console import Console

console = Console()


async def main():
    if not os.getenv("GROQ_API_KEY"):
        console.print("[bold red]❌ ERROR:[/] GROQ_API_KEY not found.")
        return

    # Update this line to use the new class name
    pipeline = ZenithOrchestrator()

    task = "Create a thread-safe Singleton pattern in Python."

    try:
        await pipeline.execute_workflow(task)
    except Exception as e:
        console.print(f"[bold bg_red] FATAL SYSTEM CRASH [/] {e}")

if __name__ == "__main__":
    asyncio.run(main())
