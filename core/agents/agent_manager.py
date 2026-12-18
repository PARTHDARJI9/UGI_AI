import json
import re
import logging
from typing import Dict, Any

from core.agents.agent_tools import AVAILABLE_TOOLS
from core.agents.agent_prompts import AGENT_SYSTEM_PROMPT

logger = logging.getLogger("ugi_core.agent.manager")

class AgentManager:
    def __init__(self, llm_interface):
        self.llm = llm_interface
        self.max_steps = 10
        
    def _parse_action(self, llm_response: str):
        """Parses the LLM response to find an Action and Action Input."""
        final_answer_match = re.search(r"Final Answer:(.*)", llm_response, re.IGNORECASE | re.DOTALL)
        if final_answer_match:
            return "final_answer", final_answer_match.group(1).strip()
            
        action_match = re.search(r"Action:\s*([^\n]+)", llm_response)
        action_input_match = re.search(r"Action Input:\s*(.*)", llm_response, re.DOTALL)
        
        if action_match and action_input_match:
            action_name = action_match.group(1).strip()
            action_input_str = action_input_match.group(1).strip()
            
            try:
                # Cleanup any potential code block markers
                action_input_str = re.sub(r"^```json\s*", "", action_input_str)
                action_input_str = re.sub(r"^```\s*", "", action_input_str)
                action_input_str = re.sub(r"```$", "", action_input_str).strip()
                action_input = json.loads(action_input_str)
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse Action Input as JSON: {action_input_str}")
                if action_name == "search_web":
                    action_input = {"query": action_input_str}
                elif action_name == "read_website":
                    action_input = {"url": action_input_str}
                else:
                    return None, None
                    
            return action_name, action_input
            
        return None, None

    def execute_task(self, user_objective: str) -> str:
        """Runs the ReAct loop until a Final Answer is reached."""
        logger.info(f"Starting agent task: {user_objective}")
        
        conversation_history = [
            {"role": "system", "content": AGENT_SYSTEM_PROMPT},
            {"role": "user", "content": f"Objective: {user_objective}\nBegin."}
        ]
        
        for step in range(self.max_steps):
            logger.info(f"Agent Step {step+1}/{self.max_steps}")
            
            # Use the LLM's raw generation (avoiding formatting wrappers if possible)
            response = self.llm.generate(conversation_history)
            if not response:
                return "Agent failed to generate a response."
                
            logger.debug(f"LLM Response:\n{response}")
            conversation_history.append({"role": "assistant", "content": response})
            
            action_name, action_input = self._parse_action(response)
            
            if action_name == "final_answer":
                logger.info("Agent completed task.")
                return action_input
                
            if not action_name:
                observation = "Observation: Invalid format. Please use 'Action: <tool>' and 'Action Input: <json>' or 'Final Answer: <answer>'."
                conversation_history.append({"role": "user", "content": observation})
                continue
                
            logger.info(f"Executing Tool: {action_name} with input {action_input}")
            
            # Using Centralized Tool Manager to enforce permissions
            from core.tool_manager.manager import tool_manager
            
            tool = tool_manager.get_tool(action_name)
            if tool:
                try:
                    tool_result = tool_manager.execute_tool(action_name, **action_input)
                    observation = f"Observation: {tool_result}"
                    
                    # Verify action outcome
                    from core.verification.verification_agent import verification_agent
                    verification_agent.llm = self.llm # Ensure it has LLM access
                    is_success = verification_agent.verify_action(action_name, user_objective, tool_result)
                    if not is_success:
                        observation += "\n[SYSTEM NOTE: Verification failed. The action did not achieve the intended goal or resulted in an error. Please adjust your approach and retry.]"
                except Exception as e:
                    observation = f"Observation: Error executing tool: {e}"
            else:
                observation = f"Observation: Tool '{action_name}' not found."
                
            logger.debug(f"Observation:\n{observation}")
            conversation_history.append({"role": "user", "content": observation})
            
        return "Agent reached maximum steps without completing the task."
