import os
import json
import asyncio
from logs.logger import logger
from memory.memory_engine import memory_engine
from core.intent_engine.engine import intent_engine
from core.intent_engine.handler import IntentHandler
from core.pipeline.state_manager import PersonaMode
from core.agents.planner_agent import planner_agent
from core.agents.executor_agent import executor_agent
from core.agents.researcher_agent import researcher_agent
from core.agents.base_agent import BaseAgent
from core.model_router.router import model_router

class AIBrain:
    """
    Refactored in Phase 6: Acts as the Agent Supervisor.
    It routes tasks to specific agents based on intent complexity.
    """
    def __init__(self, state_manager=None):
        self.state_manager = state_manager

    async def generate_response(self, user_input: str) -> str:
        """Routes the request to the appropriate agent."""
        logger.info(f"[AgentSupervisor] Received input: {user_input}")
        
        # 1. Offline Intent & Command Parsing (Instant execution for apps, media, web, volume)
        from core.ai_engine.command_router import CommandRouter
        offline_reply = CommandRouter.process_offline_command(user_input, self.state_manager)
        if offline_reply:
            logger.info(f"[AgentSupervisor] Command executed directly via CommandRouter: {offline_reply}")
            memory_engine.schedule_background_extraction(user_input, offline_reply)
            return offline_reply

        # 2. Get Context
        smart_context = memory_engine.fetch_context(user_input)
        
        # 3. Determine Complexity and Route to Agent
        # A real supervisor would use an LLM to decide this. For now, we use keywords.
        user_lower = user_input.lower()
        
        if "plan" in user_lower or "create a mission" in user_lower:
            agent = planner_agent
        elif "search" in user_lower or "research" in user_lower or "who is" in user_lower:
            agent = researcher_agent
        elif "open" in user_lower or "run" in user_lower or "volume" in user_lower:
            agent = executor_agent
        elif any(w in user_lower for w in ["look at", "what is on my screen", "webcam", "જુઓ", "સ્ક્રીન", "વેબકેમ"]):
            from core.agents.vision_agent import vision_agent
            agent = vision_agent
        else:
            # Fallback to a general conversational BaseAgent
            agent = BaseAgent(
                name="General",
                instructions="You are UGI, an intelligent, helpful, fast, and professional personal AI assistant. "
                             "When the user speaks Gujarati, respond naturally in Gujarati. "
                             "When the user speaks Hindi, respond naturally in Hindi. "
                             "When the user speaks English, respond in English. "
                             "Do not unnecessarily translate the user's language.",
                allowed_tools=[]
            )
            
        logger.info(f"[AgentSupervisor] Routing task to {agent.name} Agent.")
        
        try:
            ai_reply = await agent.execute(user_input, smart_context)
            
            # Check for API error / empty response
            if not ai_reply or ai_reply.startswith("Error:"):
                logger.warning(f"[AgentSupervisor] Agent returned error: {ai_reply}")
                return "હા બોસ, હું તમારી વાત સમજી ગયો છું, પણ અત્યારે AI સર્વર સાથે જોડાણ નથી. ઑફલાઇન કમાન્ડ્સ સંપૂર્ણ ચાલુ છે."

            # Phase 9: Verification & Self-Healing Loop
            # Only verify complex agents (Executor, Planner, Researcher)
            if agent.name in ["Executor", "Planner", "Researcher"]:
                from core.agents.verification_agent import verification_agent
                max_retries = 2
                attempt = 0
                
                while attempt < max_retries:
                    verification = await verification_agent.verify(goal=user_input, result=ai_reply, context=smart_context)
                    if verification.get("success", True):
                        logger.info(f"[AgentSupervisor] Verification passed: {verification.get('reason')}")
                        break
                        
                    logger.warning(f"[AgentSupervisor] Verification failed: {verification.get('reason')}")
                    retry_prompt = verification.get("suggested_retry_prompt", "Please try again and fix the issue.")
                    
                    # Self-Healing Retry
                    logger.info(f"[AgentSupervisor] Self-Healing Retry {attempt + 1}/{max_retries}")
                    ai_reply = await agent.execute(f"Previous attempt failed because: {verification.get('reason')}\n{retry_prompt}", smart_context)
                    attempt += 1
            
            memory_engine.schedule_background_extraction(user_input, ai_reply)
            return ai_reply
        except Exception as e:
            logger.error(f"[AgentSupervisor] Error executing agent: {e}")
            return "માફ કરજો બોસ, આ કામ કરવામાં કોઈ સમસ્યા આવી છે. હું મદદ માટે તૈયાર છું."
