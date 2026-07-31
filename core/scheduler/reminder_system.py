from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
from logs.logger import logger

class ReminderSystem:
    def __init__(self):
        self.scheduler = BackgroundScheduler()
        self.scheduler.start()
        self.tts_callback = None
        self._load_pending_reminders()
        self._schedule_system_tasks()

    def _schedule_system_tasks(self):
        """Schedule routine system maintenance tasks like memory summarization."""
        try:
            from core.memory.summarizer import run_memory_summarization
            # Run every day at 02:00 AM
            self.scheduler.add_job(run_memory_summarization, 'cron', hour=2, minute=0)
            logger.info("Scheduled Smart Memory Summarization job for 02:00 AM daily.")
        except Exception as e:
            logger.error(f"Error scheduling system tasks: {e}")

    def _load_pending_reminders(self):
        from memory.db_manager import db
        pending = db.get_pending_reminders()
        now = datetime.now()
        for r in pending:
            try:
                run_date = datetime.strptime(r["run_date"], "%Y-%m-%d %H:%M:%S")
                if run_date > now:
                    self.scheduler.add_job(self._trigger_reminder, 'date', run_date=run_date, args=[r["task"], r["id"]])
                    logger.info(f"Loaded pending reminder: '{r['task']}' at {run_date}")
                else:
                    # Mark expired reminders as completed if we missed them
                    db.mark_reminder_completed(r["id"])
            except Exception as e:
                logger.error(f"Error loading reminder {r}: {e}")

    def register_tts_callback(self, callback):
        """Register the TTS speaking function to be called when a reminder triggers."""
        self.tts_callback = callback

    def add_reminder(self, task: str, run_date: datetime):
        """Schedules a reminder to speak a specific task at a given time."""
        from memory.db_manager import db
        run_date_str = run_date.strftime('%Y-%m-%d %H:%M:%S')
        db_id = db.save_reminder(task, run_date_str)
        try:
            self.scheduler.add_job(self._trigger_reminder, 'date', run_date=run_date, args=[task, db_id])
            logger.info(f"Scheduled reminder: '{task}' at {run_date}")
            return f"Scheduled reminder for {run_date_str}."
        except Exception as e:
            logger.error(f"Failed to add reminder: {e}")
            return f"Error scheduling reminder: {e}"

    def _trigger_reminder(self, task: str, db_id: int = -1):
        if db_id != -1:
            from memory.db_manager import db
            db.mark_reminder_completed(db_id)
            
        is_action = False
        message = ""
        
        if task.startswith("WORKFLOW:"):
            is_action = True
            wf_name = task.replace("WORKFLOW:", "").strip()
            logger.info(f"Triggering Scheduled Workflow: {wf_name}")
            from automation.workflow_manager import workflow_manager
            import threading
            threading.Thread(target=workflow_manager.execute_workflow, args=(wf_name,), daemon=True).start()
            message = f"ઓટોમેશન શરૂ કરું છું: {wf_name}" # Starting automation: wf_name
        else:
            message = f"તમારું રિમાઇન્ડર: {task}" # Gujarati: "Your reminder:"
            logger.info(f"Triggering reminder: {message}")

        if self.tts_callback:
            try:
                import asyncio
                asyncio.run(self.tts_callback(message))
            except Exception as e:
                logger.error(f"Error triggering reminder TTS: {e}")

reminder_system = ReminderSystem()
