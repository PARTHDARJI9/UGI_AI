import time
import threading
from logs.logger import logger
from memory.db_manager import db

class ShutdownManager:
    """Centralized manager to orchestrate graceful shutdown of all UGI components."""
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(ShutdownManager, cls).__new__(cls)
                cls._instance.is_shutting_down = False
                cls._instance.api_server = None
                cls._instance.pipeline = None
                cls._instance.hotkeys = None
        return cls._instance

    def register_api_server(self, server):
        self.api_server = server

    def register_pipeline(self, pipeline):
        self.pipeline = pipeline

    def register_hotkeys(self, hotkeys):
        self.hotkeys = hotkeys

    def shutdown(self):
        """Execute the graceful shutdown sequence safely."""
        with self._lock:
            if self.is_shutting_down:
                return
            self.is_shutting_down = True
            
        logger.info("=========================================")
        logger.info("Initiating Graceful Shutdown Sequence...")
        logger.info("=========================================")

        # 1. Stop Networking (Reject new mobile requests)
        if self.api_server:
            logger.info("[1/4] Stopping Mobile API Server...")
            self.api_server.should_exit = True
        else:
            logger.info("[1/4] Mobile API Server not registered.")

        # 2. Stop Core Pipeline (Releases Microphone & Unloads RAM)
        if self.pipeline:
            logger.info("[2/4] Stopping Core AI Pipeline...")
            try:
                self.pipeline.stop()
            except Exception as e:
                logger.error(f"Error stopping Pipeline: {e}")
        else:
            logger.info("[2/4] Pipeline not registered.")

        # 3. Clean up Hotkeys
        if self.hotkeys:
            logger.info("[3/4] Unregistering Global Hotkeys...")
            try:
                # If hotkeys has a stop method
                if hasattr(self.hotkeys, 'stop'):
                    self.hotkeys.stop()
            except Exception as e:
                logger.error(f"Error stopping Hotkeys: {e}")
        else:
            logger.info("[3/4] Hotkeys not registered.")

        # 4. Save State & Database
        logger.info("[4/4] Flushing Memory and Database...")
        try:
            db.close()
            from core.utils.memory_manager import MemoryManager
            MemoryManager.aggressive_cleanup()
        except Exception as e:
            logger.error(f"Error closing Database: {e}")

        # Sleep briefly to allow OS threads to detach
        time.sleep(0.5)
        logger.info("Shutdown Sequence Complete. Exiting cleanly.")
        
shutdown_manager = ShutdownManager()
