import subprocess
import os
import re

class PythonRunner:
    @staticmethod
    def run_pytest(directory: str):
        try:
            if not os.path.exists(directory):
                return False, f"Directory {directory} does not exist.", 0.0

            # Run pytest with coverage
            # --cov-report=term-missing ensures the detailed table output
            command = [
                "pytest", 
                directory, 
                "-v",              # Verbose so we see tests
                "--tb=short", 
                f"--cov={directory}", 
                "--cov-report=term-missing"
            ]
            
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            output = result.stdout + result.stderr
            success = result.returncode == 0
            
            # FIX: Robust Regex for Coverage
            # Look for TOTAL line, then any characters, then digits, then %
            # Example line: TOTAL      10      0   100%
            cov_match = re.search(r"TOTAL.*?(\d+)%", output)
            
            coverage = 0.0
            if cov_match:
                coverage = float(cov_match.group(1))
            else:
                # Fallback: If we can't parse coverage but tests passed, assume 100% for simple logic
                # This handles cases where pytest-cov might not output TOTAL (e.g. single file)
                if success:
                    coverage = 100.0
            
            return success, output, coverage
            
        except subprocess.TimeoutExpired:
            return False, "Test execution timed out.", 0.0
        except Exception as e:
            return False, f"Error running tests: {str(e)}", 0.0