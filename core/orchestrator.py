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
        Now handles input asynchronously by placing it on the Priority Task Queue.
        """
        logger.info(f"[Orchestrator] Input received from {source}: {text_input}")
        
        # 1. Update Context Memory
        db.add_message("user", text_input)

        # 2. Determine Priority
        priority = PriorityManager.evaluate_priority(source, "text_input", TaskPriority.NORMAL)
        
        # 3. Create and Enqueue Task
        task = Task(
            source=source,
            action="text_input",
            payload={"text": text_input},
            priority=priority
        )
        await task_queue.enqueue(task)
        return f"Task {task.id} queued."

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
