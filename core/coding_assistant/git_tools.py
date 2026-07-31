import subprocess
from logs.logger import logger

class GitTools:
    """Handles Git interactions for the Coding Assistant."""
    
    @staticmethod
    def get_staged_diff() -> str:
        """Gets the git diff of currently staged files."""
        try:
            result = subprocess.run(
                ["git", "diff", "--cached"],
                capture_output=True,
                text=True
            )
            return result.stdout
        except Exception as e:
            logger.error(f"[GitTools] Failed to get diff: {e}")
            return ""

    @staticmethod
    def get_commit_prompt() -> str:
        diff = GitTools.get_staged_diff()
        if not diff:
            return "No staged changes found in git. Please `git add` your files first."
            
        return (
            "You are an expert software engineer. Review the following `git diff` and write a clean, "
            "professional Git commit message following conventional commits format (e.g. feat: ..., fix: ...). "
            "Do not include any extra chat text, just the commit message.\n\nDiff:\n" + diff[:3000]
        )
