import os
import sys
import traceback
import datetime
from memory.db_manager import db
from logs.logger import logger

class SystemMonitor:
    def __init__(self):
        self.crash_dir = "logs/crashes"
        os.makedirs(self.crash_dir, exist_ok=True)
        self._hook_exceptions()

    def _hook_exceptions(self):
        """Hook into Python's sys.excepthook to catch unhandled crashes."""
        def handle_exception(exc_type, exc_value, exc_traceback):
            if issubclass(exc_type, KeyboardInterrupt):
                sys.__excepthook__(exc_type, exc_value, exc_traceback)
                return
            self.log_crash(exc_type, exc_value, exc_traceback)
            
        sys.excepthook = handle_exception

    def log_crash(self, exc_type, exc_value, exc_traceback):
        """Logs the stack trace to a file and records an event."""
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        crash_file = os.path.join(self.crash_dir, f"crash_{timestamp}.txt")
        
        tb_str = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        
        try:
            with open(crash_file, "w", encoding="utf-8") as f:
                f.write(f"CRASH REPORT - {timestamp}\n")
                f.write("="*40 + "\n")
                f.write(tb_str)
                
            db.log_event("CRITICAL_CRASH", f"System crashed. Details in {crash_file}")
            logger.error(f"[SystemMonitor] CRITICAL CRASH SAVED TO {crash_file}")
        except Exception as e:
            logger.error(f"[SystemMonitor] Failed to write crash log: {e}")

    def log_decision(self, agent_name: str, action: str, reason: str):
        """Logs an AI decision to the timeline."""
        desc = f"[{agent_name}] Action: '{action}' | Reason: '{reason}'"
        db.log_event("AI_DECISION", desc)
        logger.info(f"[Decision Logger] {desc}")

    def log_command(self, command: str, source: str = "voice", status: str = "success"):
        db.log_command(command, source, status)

system_monitor = SystemMonitor()
