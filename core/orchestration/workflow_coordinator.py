import asyncio
import json
import os
import datetime
from typing import List, Dict, Any
from logs.logger import logger
from core.orchestration.models import Task, TaskPriority
from core.orchestration.task_queue import task_queue
from config.settings import settings

class WorkflowCoordinator:
    """Handles multi-step, stateful workflows visually built from the UI."""
    
    def __init__(self):
        self.workflows_dir = os.path.join(settings.BASE_DIR, "data", "workflows")
        os.makedirs(self.workflows_dir, exist_ok=True)
        
    def _load_workflow(self, workflow_name: str) -> dict:
        filepath = os.path.join(self.workflows_dir, f"{workflow_name.replace(' ', '_')}.json")
        if not os.path.exists(filepath):
            return None
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"[WorkflowCoordinator] Error loading workflow {workflow_name}: {e}")
            return None
            
    async def match_trigger(self, trigger_text: str) -> bool:
        """Checks if a voice input matches any workflow trigger and runs it."""
        for filename in os.listdir(self.workflows_dir):
            if filename.endswith(".json"):
                wf_name = filename[:-5]
                wf = self._load_workflow(wf_name)
                if wf and wf.get("steps"):
                    # Check first block for 'trigger'
                    first_step = wf["steps"][0]
                    if first_step.get("type") == "trigger":
                        trigger_val = str(first_step.get("value", "")).lower()
                        if trigger_val and trigger_val in trigger_text.lower():
                            await self.start_workflow(wf_name, source="voice_trigger")
                            return True
        return False
        
    async def start_workflow(self, workflow_name: str, source: str = "system"):
        wf = self._load_workflow(workflow_name)
        if not wf:
            logger.error(f"[WorkflowCoordinator] Workflow '{workflow_name}' not found.")
            return False
            
        steps = wf.get("steps", [])
        logger.info(f"[WorkflowCoordinator] Starting workflow '{workflow_name}' with {len(steps)} steps.")
        
        asyncio.create_task(self._execute_steps(workflow_name, steps, source))
        return True
        
    async def _execute_steps(self, workflow_name: str, steps: List[dict], source: str):
        # We handle 'loop' state dynamically
        iterations = 1
        current_iter = 0
        
        while current_iter < iterations:
            for index, step in enumerate(steps):
                step_type = step.get("type")
                step_val = step.get("value")
                
                if step_type == "delay":
                    delay = int(step_val) if str(step_val).isdigit() else 0
                    if delay > 0:
                        logger.debug(f"[WorkflowCoordinator] [{workflow_name}] Delaying {delay}s")
                        await asyncio.sleep(delay)
                        
                elif step_type == "action":
                    task = Task(
                        source=source,
                        action="text_input", # Defaulting to text_input for dynamic actions for now
                        payload={"text": step_val},
                        priority=TaskPriority.NORMAL
                    )
                    logger.debug(f"[WorkflowCoordinator] [{workflow_name}] Injecting Action: {step_val}")
                    await task_queue.enqueue(task)
                    
                elif step_type == "if_else":
                    # Very basic eval for time (e.g., 'time > 18:00')
                    # In a real engine, you'd use a sandboxed AST evaluator.
                    if "time >" in str(step_val):
                        hour_check = int(str(step_val).split(">")[1].split(":")[0].strip())
                        if datetime.datetime.now().hour <= hour_check:
                            logger.info(f"[WorkflowCoordinator] If-Else condition failed, aborting workflow.")
                            return # Exit workflow
                            
                elif step_type == "loop":
                    loop_count = int(step_val) if str(step_val).isdigit() else 1
                    iterations = loop_count
                    
            current_iter += 1

workflow_coordinator = WorkflowCoordinator()
