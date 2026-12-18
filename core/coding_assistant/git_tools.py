import subprocess
import os
from logs.logger import logger

class GitTools:
    """Handles Git & GitHub interactions for the Coding Assistant and Agentic OS."""
    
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
    def get_status() -> str:
        """Gets concise git workspace status."""
        try:
            result = subprocess.run(
                ["git", "status", "-s"],
                capture_output=True,
                text=True
            )
            return result.stdout or "Working directory clean."
        except Exception as e:
            return f"Git status error: {e}"

    @staticmethod
    def get_branches() -> str:
        """Lists local and remote git branches."""
        try:
            result = subprocess.run(
                ["git", "branch", "-a"],
                capture_output=True,
                text=True
            )
            return result.stdout
        except Exception as e:
            return f"Git branch error: {e}"

    @staticmethod
    def get_recent_commits(limit: int = 5) -> str:
        """Fetches the latest commit log history."""
        try:
            result = subprocess.run(
                ["git", "log", f"-n{limit}", "--oneline"],
                capture_output=True,
                text=True
            )
            return result.stdout
        except Exception as e:
            return f"Git log error: {e}"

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

# Register tools in ToolManager
from core.tool_manager.manager import tool_manager
from core.tool_manager.permission_system import RiskLevel

def git_status_tool() -> str:
    """Returns the current Git repository status and modified files."""
    return GitTools.get_status()

def git_diff_tool() -> str:
    """Returns the staged diff of current changes."""
    return GitTools.get_staged_diff() or "No staged changes."

def git_commits_tool(count: str = "5") -> str:
    """Returns recent git commit history."""
    try:
        c = int(count)
    except ValueError:
        c = 5
    return GitTools.get_recent_commits(c)

tool_manager.register_tool("git_status", git_status_tool, "Checks current Git modified files and staged status.", RiskLevel.LOW)
tool_manager.register_tool("git_diff", git_diff_tool, "Shows the staged Git diff.", RiskLevel.LOW)
tool_manager.register_tool("git_commits", git_commits_tool, "Retrieves recent Git commit history.", RiskLevel.LOW)
