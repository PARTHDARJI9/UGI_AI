import logging
import inspect
from core.tool_manager.permission_system import permission_system, RiskLevel

logger = logging.getLogger("ugi_core.tool_manager.manager")

class ToolRegistry:
    def __init__(self):
        self._tools = {}
        
    def register_tool(self, name: str, func, description: str, category: str = "SYSTEM", risk_level: RiskLevel = RiskLevel.LOW):
        self._tools[name] = {
            "func": func,
            "description": description,
            "category": category,
            "risk_level": risk_level
        }
        logger.info(f"[ToolManager] Registered tool: {name} (Category: {category}, Risk: {risk_level.name})")
        
    def get_tool(self, name: str):
        return self._tools.get(name)
        
    def list_tools(self):
        return [
            {
                "name": name,
                "description": info["description"],
                "category": info["category"],
                "risk_level": info["risk_level"].name
            } for name, info in self._tools.items()
        ]
        
    def _create_error(self, name: str, code: str, message: str) -> dict:
        return {
            "success": False,
            "tool": name,
            "action": "execute",
            "target": "unknown",
            "verified": False,
            "message": message,
            "error_code": code
        }

    def execute_tool(self, name: str, **kwargs) -> dict:
        tool = self.get_tool(name)
        if not tool:
            return self._create_error(name, "TOOL_NOT_FOUND", f"Tool '{name}' not found.")
            
        risk_level = tool["risk_level"]
        
        # 1. Permission Check
        if permission_system.requires_approval(risk_level):
            # We use request_sync_approval to block until UI answers.
            # (Assuming UI handles this if implemented, else default to False for safety)
            approved = permission_system.request_sync_approval(name, risk_level.name, timeout=60)
            if not approved:
                return self._create_error(name, "PERMISSION_DENIED", f"Action '{name}' requires explicit user approval.")
                
        # 2. Execution
        func = tool["func"]
        try:
            logger.info(f"[ToolManager] Executing {name} with arguments {kwargs}")
            
            # Helper to wrap result in standardized dict if not already
            def normalize_result(res):
                if isinstance(res, dict) and "success" in res:
                    return res
                # Fallback for old tools that return strings or (bool, str) tuples
                if isinstance(res, tuple) and len(res) == 2 and isinstance(res[0], bool):
                    return {
                        "success": res[0], "tool": name, "action": "execute",
                        "target": str(kwargs), "verified": res[0], "message": str(res[1])
                    }
                return {
                    "success": True, "tool": name, "action": "execute",
                    "target": str(kwargs), "verified": True, "message": str(res)
                }

            if inspect.iscoroutinefunction(func):
                import asyncio
                try:
                    loop = asyncio.get_running_loop()
                    # In a real async environment, returning a task might break synchronous callers.
                    # This method ideally should be `async def execute_tool`. 
                    # If called synchronously, it will try to run it.
                    res = loop.create_task(func(**kwargs))
                    # Note: returning a task breaks the dict contract. We assume execute_tool is mostly awaited.
                    # We will refactor this if callers are entirely async.
                    return normalize_result(res)
                except RuntimeError:
                    res = asyncio.run(func(**kwargs))
                    return normalize_result(res)
            else:
                res = func(**kwargs)
                return normalize_result(res)
                
        except Exception as e:
            logger.error(f"[ToolManager] Tool execution failed: {e}")
            return self._create_error(name, "EXECUTION_ERROR", str(e))

tool_manager = ToolRegistry()

# Ensure tools are registered
try:
    import core.agents.agent_tools
except ImportError:
    pass
