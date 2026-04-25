import asyncio
import os
from orchestrator.core.workflow import ZenithOrchestrator
from rich.console import Console

console = Console()


async def main():
    # Final check for the API Key
    if not os.getenv("GROQ_API_KEY"):
        console.print(
            "[bold red]❌ ERROR:[/] GROQ_API_KEY not found in environment.")
        return

    # Initialize the Zenith Orchestrator
    pipeline = ZenithOrchestrator()

    task = "Create a thread-safe Singleton pattern in Python with a database connection simulation."

    try:
        await pipeline.execute_workflow(task)
    except Exception as e:
        console.print(f"[bold bg_red] FATAL SYSTEM CRASH [/] {e}")

if __name__ == "__main__":
    # Standard entry for the final version
    asyncio.run(main())
