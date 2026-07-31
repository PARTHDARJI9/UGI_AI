import asyncio
import traceback
from typing import Callable, Any
from logs.logger import logger
from core.orchestration.models import Task, TaskStatus
from core.orchestration.task_queue import task_queue

class RetryMechanism:
    """Handles exponential backoff and retry for failed tasks."""
    
    @staticmethod
    async def handle_failure(task: Task, error_msg: str):
        task.error = error_msg
        if task.retries < task.max_retries:
            task.retries += 1
            task.status = TaskStatus.RETRIED
            backoff_time = 2 ** task.retries # 2, 4, 8 seconds
            logger.warning(f"[RetryMechanism] Task {task.id} failed. Retrying in {backoff_time}s... (Attempt {task.retries}/{task.max_retries})")
            
            # Delay in background, then re-enqueue
            async def delayed_enqueue():
                await asyncio.sleep(backoff_time)
                await task_queue.enqueue(task)
                
            asyncio.create_task(delayed_enqueue())
        else:
            task.status = TaskStatus.FAILED
            logger.error(f"[RetryMechanism] Task {task.id} FAILED permanently after {task.max_retries} retries. Error: {error_msg}")

class JobManager:
    def __init__(self, dispatcher: Callable):
        self.dispatcher = dispatcher
        self.is_running = False
        self.workers = []
        
    async def start_workers(self, num_workers: int = 3):
        """Start consumer loops that pull from the Priority Queue."""
        self.is_running = True
        for i in range(num_workers):
            worker = asyncio.create_task(self._worker_loop(f"Worker-{i}"))
            self.workers.append(worker)
        logger.info(f"[JobManager] Started {num_workers} parallel task workers.")
        
    async def stop_workers(self):
        self.is_running = False
        for w in self.workers:
            w.cancel()
        await asyncio.gather(*self.workers, return_exceptions=True)
        self.workers.clear()
        logger.info("[JobManager] Stopped all workers.")
        
    async def _worker_loop(self, worker_name: str):
        while self.is_running:
            try:
                task = await task_queue.dequeue()
                logger.debug(f"[{worker_name}] Executing Task: {task.id} ({task.action})")
                
                try:
                    # Execute the task via the dispatcher
                    result = await self.dispatcher(task)
                    task.result = result
                    task.status = TaskStatus.COMPLETED
                    logger.debug(f"[{worker_name}] Task {task.id} Completed.")
                except Exception as e:
                    error_trace = traceback.format_exc()
                    await RetryMechanism.handle_failure(task, str(e))
                finally:
                    task_queue.task_done()
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"[{worker_name}] Critical error in loop: {e}")
                await asyncio.sleep(1)
