import subprocess
import os
from logs.logger import logger

class CodeAnalyzer:
    """Runs static analysis on Python files using pylint and bandit."""
    
    @staticmethod
    def run_pylint(filepath: str) -> str:
        """Runs pylint for bug detection and performance analysis."""
        if not os.path.exists(filepath):
            return f"Error: File {filepath} not found."
            
        try:
            import sys
            result = subprocess.run(
                [sys.executable, "-m", "pylint", filepath],
                capture_output=True,
                text=True
            )
            # Pylint usually returns non-zero if there are warnings/errors
            output = result.stdout
            if not output.strip():
                output = result.stderr
            return output[:2000] # Truncate to avoid blowing up LLM context
        except Exception as e:
            logger.error(f"[CodeAnalyzer] Pylint failed: {e}")
            return f"Failed to run pylint: {str(e)}"

    @staticmethod
    def run_bandit(filepath: str) -> str:
        """Runs bandit for security analysis."""
        if not os.path.exists(filepath):
            return f"Error: File {filepath} not found."
            
        try:
            import sys
            result = subprocess.run(
                [sys.executable, "-m", "bandit", "-r", filepath],
                capture_output=True,
                text=True
            )
            return result.stdout[:2000]
        except Exception as e:
            logger.error(f"[CodeAnalyzer] Bandit failed: {e}")
            return f"Failed to run bandit: {str(e)}"
            
    @staticmethod
    def full_review(filepath: str) -> dict:
        """Combines bug detection, perf analysis, and security."""
        return {
            "pylint_report": CodeAnalyzer.run_pylint(filepath),
            "security_report": CodeAnalyzer.run_bandit(filepath)
        }
