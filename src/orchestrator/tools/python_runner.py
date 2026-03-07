# src/orchestrator/tools/python_runner.py
import subprocess
import os

class PythonRunner:
    @staticmethod
    def run_pytest(directory: str):
        """
        Runs pytest on the specified directory.
        Returns: (success: bool, output: str)
        """
        try:
            # We run pytest with -q (quiet) and --tb=short for cleaner output
            result = subprocess.run(
                ["pytest", directory, "-q", "--tb=short"],
                capture_output=True,
                text=True,
                timeout=60
            )
            return result.returncode == 0, result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            return False, "Test execution timed out."
        except Exception as e:
            return False, f"Error running tests: {str(e)}"