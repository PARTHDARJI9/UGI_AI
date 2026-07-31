import asyncio
from typing import Any
from logs.logger import logger
from core.orchestration.models import Task, TaskPriority
from core.orchestration.task_queue import task_queue

class ModuleDispatcher:
    """Routes tasks to the appropriate execution module."""
    
    def __init__(self):
        # We will dynamically load modules as needed to avoid circular imports
        pass

    async def dispatch(self, task: Task) -> Any:
        action = task.action.lower()
        payload = task.payload
        logger.info(f"[Dispatcher] Routing task action: {action}")
        
        if action == "voice_input" or action == "text_input":
            # Pass to AI Brain
            from core.ai_engine.ai_engine import AIBrain
            # We assume a stateless/shared instance or we instantiate a fresh one
            brain = AIBrain() 
            result = await brain.generate_response(payload.get("text", ""))
            
            # If this is voice, we might want to publish an event that AI spoke
            from core.orchestration.event_bus import event_bus
            await event_bus.publish("ai_response_generated", {"text": result, "source": task.source})
            return result
            
        elif action == "execute_pc_command":
            from automation.pc_control import PCController
            # Since this is synchronous, run in thread
            cmd = payload.get("command")
            result = await asyncio.to_thread(PCController.execute_system_command, cmd)
            return result
            
        elif action == "workflow_step":
            # Handled by WorkflowCoordinator indirectly, but if a raw step comes here
            logger.debug(f"[Dispatcher] Executing workflow step: {payload}")
            return True
            
        else:
            logger.warning(f"[Dispatcher] Unknown action: {action}")
            raise ValueError(f"Unknown task action: {action}")

module_dispatcher = ModuleDispatcher()
