"""
UGI AI - Unified Agent System Architecture
Consolidated agents package supporting both Multi-Agent operations and legacy ReAct loops.
"""

from core.agents.base_agent import BaseAgent
from core.agents.agent_manager import AgentManager
from core.agents.planner_agent import PlannerAgent, planner_agent
from core.agents.researcher_agent import ResearcherAgent, researcher_agent
from core.agents.executor_agent import ExecutorAgent, executor_agent
from core.agents.vision_agent import VisionAgent, vision_agent
from core.agents.verification_agent import VerificationAgent, verification_agent
from core.agents.agent_prompts import AGENT_SYSTEM_PROMPT
from core.agents.agent_tools import AVAILABLE_TOOLS

__all__ = [
    "BaseAgent",
    "AgentManager",
    "PlannerAgent",
    "planner_agent",
    "ResearcherAgent",
    "researcher_agent",
    "ExecutorAgent",
    "executor_agent",
    "VisionAgent",
    "vision_agent",
    "VerificationAgent",
    "verification_agent",
    "AGENT_SYSTEM_PROMPT",
    "AVAILABLE_TOOLS",
]
