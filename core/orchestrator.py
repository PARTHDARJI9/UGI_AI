import asyncio
from logs.logger import logger
from memory.db_manager import db

# New Orchestration Layer Imports
from core.orchestration.event_bus import event_bus
from core.orchestration.task_queue import task_queue, PriorityManager
from core.orchestration.models import Task, TaskPriority
from core.orchestration.job_manager import JobManager
from core.orchestration.module_dispatcher import module_dispatcher
from core.orchestration.workflow_coordinator import workflow_coordinator

# Phase 2: Agentic OS Integration Imports
from core.intent_engine.engine import intent_engine
from core.context_engine.context_engine import context_engine
from core.model_router.router import model_router
from core.tool_manager.manager import tool_manager
from core.mission_system.mission_manager import mission_manager
from core.verification.verification_agent import verification_agent

class CentralAIController:
    """
    NEW AI ORCHESTRATOR LAYER (Central Brain Controller)
    This orchestrates User Inputs and Events across all isolated modules asynchronously.
    """
    def __init__(self, state_manager=None):
        self.state_manager = state_manager
        self.job_manager = JobManager(dispatcher=module_dispatcher.dispatch)
        
        # Subscribe to internal events
        event_bus.subscribe("app_opened", self._on_app_opened)
        event_bus.subscribe("user_idle", self._on_user_idle)

    async def start(self):
        """Starts the Orchestrator, spinning up the task consumer threads."""
        logger.info("[Orchestrator] Starting Central AI Controller...")
        await self.job_manager.start_workers(num_workers=3)
        
        # Phase 7: MCP Server Connection (Optional)
        from core.tool_manager.mcp_client import mcp_client_manager
        from core.config import settings
        mcp_command = settings.get("MCP_SERVER_COMMAND")
        if mcp_command:
            args = settings.get("MCP_SERVER_ARGS", "").split()
            mcp_client_manager.connect_and_register(
                server_name="default_mcp",
                command=mcp_command,
                args=args
            )

    async def stop(self):
        """Stops the Orchestrator gracefully."""
        logger.info("[Orchestrator] Stopping Central AI Controller...")
        await self.job_manager.stop_workers()

    def process_input(self, text_input: str, source: str = "voice"):
        """
        Synchronous wrapper for processing input.
        If called from a running event loop, it will create a task. Otherwise it will use asyncio.run.
        """
        try:
            loop = asyncio.get_running_loop()
            return loop.create_task(self.process_input_async(text_input, source))
        except RuntimeError:
            return asyncio.run(self.process_input_async(text_input, source))

    async def process_input_async(self, text_input: str, source: str = "voice"):
        """
        Main entry point for all interactions.
        Sources can be: 'voice', 'mobile', 'background_event', 'terminal'
        """
        import time
        start_time = time.time()
        logger.info(f"[Orchestrator] Input received from {source}: {text_input}")
        
        # 1. Update Context Memory
        db.add_message("user", text_input)

        # 2. Intent Parsing (Phase 2 Upgrade)
        intent_data = intent_engine.parse(text_input)
        if intent_data:
            intent_name = intent_data.get("intent")
            entities = intent_data.get("entities", {})
            logger.info(f"[Orchestrator] Intent detected: {intent_name} with {entities}")
            
            # Fast Path Mapping (Deterministic Execution)
            fast_path_tools = {
                "open_app": ("open_application", {"app_name": entities.get("app_name")}),
                "close_window": ("close_window", {}),
                "volume_up": ("system_control", {"action": "volume_up"}),
                "volume_down": ("system_control", {"action": "volume_down"}),
                "volume_mute": ("system_control", {"action": "volume_mute"}),
                "play_youtube": ("play_youtube", {"query": entities.get("query")}),
                # add more mappings here as tools are built
            }
            
            if intent_name in fast_path_tools:
                tool_name, kwargs = fast_path_tools[intent_name]
                logger.info(f"[Orchestrator] Fast path routing to ToolManager: {tool_name}")
                
                # Execute tool synchronously or asynchronously via ToolManager
                result = tool_manager.execute_tool(tool_name, **kwargs)
                
                if isinstance(result, asyncio.Task):
                    # In case the ToolManager wrapped it in a task
                    result = await result
                
                # Format friendly response based on verification result
                if result.get("success") and result.get("verified"):
                    # Success message is provided by the tool contract
                    response_msg = result.get("message", "Task completed successfully.")
                    logger.info(f"[Orchestrator] Fast path succeeded: {response_msg}")
                    db.add_message("ugi", response_msg)
                    return response_msg
                else:
                    err = result.get('message', 'Unknown error')
                    err_code = result.get('error_code', 'ERROR')
                    response_msg = f"Sorry, I couldn't do that. ({err_code}: {err})"
                    logger.error(f"[Orchestrator] Fast path failed: {response_msg}")
                    db.add_message("ugi", response_msg)
                    
                    elapsed = (time.time() - start_time) * 1000
                    logger.info(f"[Telemetry] Fast path completed in {elapsed:.2f}ms")
                    return response_msg

                elapsed = (time.time() - start_time) * 1000
                logger.info(f"[Telemetry] Fast path completed in {elapsed:.2f}ms")
                return response_msg

        # 3. Determine Priority & Complexity (Fallback to Agent LLM)
        priority = PriorityManager.evaluate_priority(source, "text_input", TaskPriority.NORMAL)
        
        # 4. Create and Enqueue Task
        task = Task(
            source=source,
            action="text_input",
            payload={
                "text": text_input, 
                "intent": intent_data
            },
            priority=priority
        )
        await task_queue.enqueue(task)
        
        elapsed = (time.time() - start_time) * 1000
        logger.info(f"[Telemetry] Complex routing to AIBrain queued in {elapsed:.2f}ms")
        return f"Task {task.id} queued for reasoning."

    def process_event(self, event_type: str, details: dict):
        """
        Publish an event to the Event Bus (Sync wrapper). SystemEventMonitor calls this.
        """
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(event_bus.publish(event_type, details))
        except RuntimeError:
            asyncio.run(event_bus.publish(event_type, details))

    # --- Internal Event Handlers ---
    
    async def _on_app_opened(self, details: dict):
        app_name = details.get("app_name", "unknown")
        logger.info(f"[Orchestrator] Event Handled: App Opened - {app_name}")
        # Could queue a background task to log this
        task = Task(
            source="system",
            action="log_app_usage",
            payload={"app_name": app_name},
            priority=TaskPriority.LOW
        )
        await task_queue.enqueue(task)

    async def _on_user_idle(self, details: dict):
        idle_time = details.get("idle_time", 0)
        logger.info(f"[Orchestrator] Event Handled: User Idle for {idle_time}s")
        if idle_time > 300:
            logger.info("[Orchestrator] Activating screen saver/lock.")
            task = Task(
                source="system",
                action="execute_pc_command",
                payload={"command": "rundll32.exe user32.dll,LockWorkStation"},
                priority=TaskPriority.HIGH
            )
            await task_queue.enqueue(task)

    def trigger_workflow(self, workflow_name: str):
        """Helper to trigger a workflow via the coordinator."""
        asyncio.create_task(workflow_coordinator.start_workflow(workflow_name))

# Global instance
orchestrator = CentralAIController()
