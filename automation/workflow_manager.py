import time
from logs.logger import setup_logger
from automation.pc_control import PCController
from memory.db_manager import db

activity_logger = setup_logger("activity_workflow")

class WorkflowManager:
    @staticmethod
    def execute_workflow(workflow_name: str) -> str:
        activity_logger.info(f"Attempting to execute workflow: {workflow_name}")
        workflows = db.get_workflows()
        
        target_workflow = None
        for wf in workflows:
            if wf["name"].lower() == workflow_name.lower():
                target_workflow = wf
                break
                
        if not target_workflow:
            return f"Workflow '{workflow_name}' not found in database."
            
        actions = target_workflow.get("actions", [])
        if not actions:
            return f"Workflow '{workflow_name}' has no actions defined."
            
        activity_logger.info(f"Executing {len(actions)} actions for workflow '{workflow_name}'")
        
        results = []
        for index, step in enumerate(actions):
            tool_name = step.get("tool")
            args = step.get("args", {})
            
            activity_logger.info(f"Step {index+1}: Executing {tool_name} with args {args}")
            
            try:
                if hasattr(PCController, tool_name):
                    method = getattr(PCController, tool_name)
                    res = method(**args)
                    results.append(f"Step {index+1} ({tool_name}): {res}")
                else:
                    results.append(f"Step {index+1} ({tool_name}): Failed (Unknown action)")
            except Exception as e:
                activity_logger.error(f"Error executing step {index+1}: {e}")
                results.append(f"Step {index+1} ({tool_name}): Error - {e}")
                
            # Crucial: Sleep slightly between steps so Windows has time to open apps
            time.sleep(1.5)
            
        return f"Workflow '{workflow_name}' completed. Summary:\n" + "\n".join(results)

workflow_manager = WorkflowManager()
