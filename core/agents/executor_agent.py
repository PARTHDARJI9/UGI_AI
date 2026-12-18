from core.agents.base_agent import BaseAgent

class ExecutorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Executor",
            instructions="You are the Executor Agent. Your job is to run tools and perform actions on the local PC and smart home.",
            allowed_tools=["open_app", "system_control", "execute_command", "click_on_text", "toggle_device"]
        )

executor_agent = ExecutorAgent()
