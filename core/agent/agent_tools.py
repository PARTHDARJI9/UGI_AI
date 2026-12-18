"""
Compatibility wrapper for core.agent.agent_tools.
Consolidated into core.agents.agent_tools.
"""
from core.agents.agent_tools import (
    save_memory,
    search_memory,
    clear_memory,
    save_report,
    tool_open_app,
    tool_take_screenshot,
    tool_play_on_youtube,
    tool_search_web,
    AVAILABLE_TOOLS,
)

__all__ = [
    "save_memory",
    "search_memory",
    "clear_memory",
    "save_report",
    "tool_open_app",
    "tool_take_screenshot",
    "tool_play_on_youtube",
    "tool_search_web",
    "AVAILABLE_TOOLS",
]
