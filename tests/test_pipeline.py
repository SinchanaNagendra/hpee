# tests/test_pipeline.py
import sys
import os
import glob
sys.path.append(".")

from src.orchestrator.core.workflow import WorkflowOrchestrator
import shutil

def cleanup():
    if os.path.exists("output"):
        shutil.rmtree("output")

def test_pipeline():
    print("--- Testing Full Pipeline: Coder + Tester ---")
    
    # 1. Setup
    cleanup()
    orchestrator = WorkflowOrchestrator()
    
    # 2. Run Pipeline
    requirement = "Create a Python function that checks if a number is prime."
    orchestrator.run(requirement)
    
    # 3. Verify Files Exist (Generic check)
    py_files = glob.glob("output/*.py")
    test_files = glob.glob("output/test_*.py")
    
    assert len(py_files) > 0, "No source code created!"
    assert len(test_files) > 0, "No test code created!"
    
    print(f"\n✅ Full Pipeline Test Passed. Found {len(py_files)} files.")
    print("Files generated:", [os.path.basename(f) for f in py_files])
    
    # Optional: Cleanup
    # cleanup()

if __name__ == "__main__":
    test_pipeline()