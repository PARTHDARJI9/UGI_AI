import json
from logs.logger import logger
from core.model_router.router import model_router
from core.tool_manager.manager import tool_manager
from typing import List, Dict, Any

class BaseAgent:
    def __init__(self, name: str, instructions: str, allowed_tools: List[str]):
        self.name = name
        self.instructions = instructions + (
            "\n\nPERSONALITY RULES:\n"
            "You are UGI, an intelligent, helpful, fast, and professional personal AI assistant. "
            "When the user speaks Gujarati, respond naturally in Gujarati. "
            "When the user speaks Hindi, respond naturally in Hindi. "
            "When the user speaks English, respond in English. "
            "Do not unnecessarily translate the user's language."
        )
        self.allowed_tools = allowed_tools

    def _get_tools_schema(self):
        """Dynamically generates OpenAI tool schema from ToolManager."""
        import inspect
        schemas = []
        for t in tool_manager.list_tools():
            if t["name"] in self.allowed_tools:
                tool_data = tool_manager.get_tool(t["name"])
                func = tool_data["func"]
                sig = inspect.signature(func)
                properties = {}
                required = []
                for p_name, p_param in sig.parameters.items():
                    properties[p_name] = {
                        "type": "string",
                        "description": f"Parameter {p_name}"
                    }
                    if p_param.default == inspect.Parameter.empty:
                        required.append(p_name)
                        
                schemas.append({
                    "type": "function",
                    "function": {
                        "name": t["name"],
                        "description": t["description"],
                        "parameters": {
                            "type": "object",
                            "properties": properties,
                            "required": required
                        }
                    }
                })
        return schemas

    async def execute(self, prompt: str, context: str = "") -> str:
        """Executes the agent's primary loop with native tool calling."""
        logger.info(f"[Agent:{self.name}] Executing task: {prompt[:80]}...")
        
        system_prompt = f"{self.instructions}\n\nContext:\n{context}"
        
        # Format tool descriptions for system prompt context
        if self.allowed_tools:
            available_desc = []
            for t in tool_manager.list_tools():
                if t["name"] in self.allowed_tools:
                    available_desc.append(f"- `{t['name']}`: {t['description']}")
            if available_desc:
                system_prompt += "\n\nAvailable Tools:\n" + "\n".join(available_desc)
                # No longer require text-based ReAct formatting, as we use native tool calling

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ]
        
        schemas = self._get_tools_schema()
        
        # Call the router asynchronously, allowing it to return a Message object if tools are used
        response_obj, reply = await model_router.generate_async(
            messages=messages,
            complexity="advanced",
            tools=schemas if schemas else None
        )
        
        # Check if the LLM decided to call a tool natively
        if hasattr(reply, "tool_calls") and reply.tool_calls:
            tool_call = reply.tool_calls[0]
            action_name = tool_call.function.name
            action_input_raw = tool_call.function.arguments
            
            try:
                action_args = json.loads(action_input_raw)
            except Exception:
                action_args = {}
                
            logger.info(f"[Agent:{self.name}] Native Tool Call: {action_name} with {action_args}")
            
            try:
                from admin_panel.server import broadcast_tool_event
                broadcast_tool_event(action_name, "executing", progress=50, output="AI is thinking...")
            except Exception:
                pass
            
            # Execute tool through ToolManager
            if action_name in self.allowed_tools:
                tool_output = tool_manager.execute_tool(action_name, **action_args)
            else:
                tool_output = {"success": False, "message": f"Tool {action_name} not allowed for this agent."}
            
            try:
                from admin_panel.server import broadcast_tool_event
                if tool_output.get("success", False):
                    broadcast_tool_event(action_name, "completed", progress=100, output="Execution completed.")
                else:
                    broadcast_tool_event(action_name, "failed", progress=100, output="Execution failed.")
            except Exception:
                pass
            
            # Append the assistant's tool call message
            messages.append({"role": "assistant", "content": None, "tool_calls": [tool_call]})
            # Append the tool's response
            messages.append({"role": "tool", "name": action_name, "content": str(tool_output)})
            
            # Get final response synthesis via stream
            from core.orchestration.event_bus import event_bus
            final_reply = ""
            async for chunk in model_router.generate_stream_async(messages, complexity="advanced"):
                final_reply += chunk
                await event_bus.publish("ai_response_stream_chunk", {"chunk": chunk, "source": "voice"})
            return final_reply
            
        # Fallback check for legacy text ReAct (in case model ignores native tool call)
        if isinstance(reply, str):
            import re
            action_match = re.search(r"Action:\s*([a-zA-Z0-9_]+)", reply)
            action_input_match = re.search(r"Action Input:\s*(\{.*\}|[^\n]+)", reply, re.DOTALL)
            
            if action_match and action_match.group(1).strip() in self.allowed_tools:
                action_name = action_match.group(1).strip()
                action_input_raw = action_input_match.group(1).strip() if action_input_match else "{}"
                
                try:
                    action_args = json.loads(action_input_raw)
                except Exception:
                    action_args = {"query": action_input_raw}
                    
                logger.info(f"[Agent:{self.name}] Fallback Text Tool Call: {action_name} with {action_args}")
                
                try:
                    from admin_panel.server import broadcast_tool_event
                    broadcast_tool_event(action_name, "executing", progress=50, output="AI is thinking...")
                except Exception:
                    pass

                tool_output = tool_manager.execute_tool(action_name, **action_args)
                
                try:
                    from admin_panel.server import broadcast_tool_event
                    if tool_output.get("success", False):
                        broadcast_tool_event(action_name, "completed", progress=100, output="Execution completed.")
                    else:
                        broadcast_tool_event(action_name, "failed", progress=100, output="Execution failed.")
                except Exception:
                    pass
                
                follow_up_prompt = f"Goal: {prompt}\n\nTool '{action_name}' returned:\n{tool_output}\n\nProvide the final comprehensive response to the user."
                messages.append({"role": "assistant", "content": reply})
                messages.append({"role": "user", "content": follow_up_prompt})
                
                from core.orchestration.event_bus import event_bus
                final_reply = ""
                async for chunk in model_router.generate_stream_async(messages, complexity="advanced"):
                    final_reply += chunk
                    await event_bus.publish("ai_response_stream_chunk", {"chunk": chunk, "source": "voice"})
                return final_reply
                
            # If no tools were matched, we should simulate streaming it since it's the final reply
            from core.orchestration.event_bus import event_bus
            # We already have the full string, but for UI/TTS we can just publish it as one chunk 
            await event_bus.publish("ai_response_stream_chunk", {"chunk": reply, "source": "voice"})
            return reply

        return getattr(reply, "content", str(reply))
