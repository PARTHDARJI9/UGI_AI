import keyboard
import os
import signal
from logs.logger import logger
from memory.db_manager import db

class EmergencyStop:
    def __init__(self):
        self.shortcut = "ctrl+alt+space"
        self._register_shortcut()

    def _register_shortcut(self):
        try:
            keyboard.add_hotkey(self.shortcut, self.trigger_stop)
            logger.info(f"[EmergencyStop] Registered global hotkey: {self.shortcut}")
        except Exception as e:
            logger.error(f"[EmergencyStop] Failed to register hotkey: {e}")

    def trigger_stop(self):
        """Immediately halts the UGI core process."""
        logger.critical("[EmergencyStop] EMERGENCY STOP TRIGGERED BY USER!")
        db.log_event("EMERGENCY_STOP", "User pressed Ctrl+Alt+Space. Hard exiting UGI.")
        
        # Hard kill the current process to stop all actions immediately
        os.kill(os.getpid(), signal.SIGTERM)

emergency_stop = EmergencyStop()
