from core.agents.base_agent import BaseAgent

class ResearcherAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Researcher",
            instructions="You are the Researcher Agent. Your job is to search the web and read websites to answer the user's questions.",
            allowed_tools=["search_web", "read_website"]
        )

researcher_agent = ResearcherAgent()
