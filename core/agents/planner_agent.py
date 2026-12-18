from core.agents.base_agent import BaseAgent
from core.mission_system.mission_manager import mission_manager
from logs.logger import logger

class PlannerAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Planner",
            instructions="You are the Planner Agent. Your job is to break down complex user requests into smaller actionable tasks and assign them to missions. You do not execute the tasks, you only plan them.",
            allowed_tools=[]
        )

    async def execute(self, prompt: str, context: str = "") -> str:
        logger.info("[PlannerAgent] Creating a mission plan...")
        mission_id = mission_manager.create_mission("Auto-Generated Mission", prompt)
        
        plan = await super().execute(f"Break this down into 3 simple steps: {prompt}", context)
        
        mission_manager.add_task_to_mission(mission_id, "Execute Plan", plan, assigned_agent="Executor")
        
        return f"Mission #{mission_id} planned successfully:\n{plan}"
        
planner_agent = PlannerAgent()
