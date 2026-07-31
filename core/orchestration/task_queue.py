import asyncio
from typing import Optional
from logs.logger import logger
from core.orchestration.models import Task, TaskPriority, TaskStatus

class TaskQueue:
    def __init__(self):
        self._queue = asyncio.PriorityQueue()
        self._task_store = {} # Keep track of tasks by ID
        
    async def enqueue(self, task: Task):
        self._task_store[task.id] = task
        await self._queue.put(task)
        logger.debug(f"[TaskQueue] Enqueued Task {task.id} with Priority {task.priority.name}")
        
    async def dequeue(self) -> Task:
        task = await self._queue.get()
        task.status = TaskStatus.RUNNING
        logger.debug(f"[TaskQueue] Dequeued Task {task.id} (Priority {task.priority.name})")
        return task
        
    def task_done(self):
        self._queue.task_done()
        
    def get_task(self, task_id: str) -> Optional[Task]:
        return self._task_store.get(task_id)

    @property
    def qsize(self):
        return self._queue.qsize()

task_queue = TaskQueue()

class PriorityManager:
    """Helper to dynamically adjust task priorities based on system state."""
    
    @staticmethod
    def evaluate_priority(source: str, action: str, current_priority: TaskPriority) -> TaskPriority:
        # Example dynamic evaluation logic
        if source == "voice":
            return TaskPriority.CRITICAL # Voice commands are always top priority
        if "background" in source.lower():
            return TaskPriority.BACKGROUND
        return current_priority
