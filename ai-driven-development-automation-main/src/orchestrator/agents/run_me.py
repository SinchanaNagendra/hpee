from orchestrator.core.workflow import WorkflowOrchestrator
import asyncio
import os
import sys

# Add src to path
sys.path.append(os.path.join(os.getcwd(), "src"))


async def main():
    # This matches your specific folder structure
    orchestrator = WorkflowOrchestrator()
    task = "Write a python script to analyze student thesis data"
    await orchestrator.execute_workflow(task)

if __name__ == "__main__":
    asyncio.run(main())
