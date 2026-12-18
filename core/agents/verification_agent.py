from core.agents.base_agent import BaseAgent
from logs.logger import logger
from core.verification.verification_service import verification_service

class VerificationAgent(BaseAgent):
    """
    Multi-Agent architecture VerificationAgent.
    Acts as an autonomous BaseAgent delegating verification evaluation to VerificationService.
    """
    def __init__(self):
        super().__init__(
            name="Verification",
            instructions="""You are the Verification Agent. 
Your job is to analyze the original GOAL and the actual RESULT of a task.
You must output ONLY a JSON object exactly matching this schema, with no markdown formatting or other text:
{
    "success": true or false,
    "reason": "short explanation of why",
    "suggested_retry_prompt": "if success is false, what should the agent try instead? if true, leave empty"
}""",
            allowed_tools=[]
        )

    async def verify(self, goal: str, result: str, context: str = "") -> dict:
        """Verifies if the result met the goal using the unified VerificationService."""
        logger.info("[VerificationAgent] Delegating outcome verification to VerificationService...")
        return await verification_service.verify_goal(goal=goal, result=result, context=context)

verification_agent = VerificationAgent()

__all__ = ["VerificationAgent", "verification_agent"]
