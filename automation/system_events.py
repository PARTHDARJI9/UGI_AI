import time
import threading
from logs.logger import logger

class SystemEventMonitor:
    """
    PHASE 9: PC Always-On Agent (Auto Event Listening)
    Passively monitors system events like idle time and active application.
    """
    def __init__(self, orchestrator):
        self.orchestrator = orchestrator
        self.running = False
        
    def start(self):
        self.running = True
        threading.Thread(target=self._monitor_loop, daemon=True).start()
        logger.info("[SystemEventMonitor] Started monitoring PC events.")
        
    def stop(self):
        self.running = False
        
    def _monitor_loop(self):
        try:
            import psutil
            import win32api
        except ImportError:
            logger.warning("[SystemEventMonitor] Required modules missing (psutil, pywin32). Running in mock mode.")
            psutil = None
            
        last_idle_report = 0
        last_app = ""
        
        while self.running:
            time.sleep(5)
            
            # Simple idle detection (Windows)
            if psutil:
                try:
                    idle_time = (win32api.GetTickCount() - win32api.GetLastInputInfo()) / 1000.0
                    if idle_time > 300 and (time.time() - last_idle_report) > 300: # 5 minutes idle
                        self.orchestrator.process_event("user_idle", {"idle_time": idle_time})
                        last_idle_report = time.time()
                except Exception as e:
                    pass
                    
                # We could also use win32gui to get active window
                try:
                    import win32gui
                    import win32process
                    window = win32gui.GetForegroundWindow()
                    pid = win32process.GetWindowThreadProcessId(window)[1]
                    process = psutil.Process(pid)
                    app_name = process.name()
                    
                    if app_name != last_app and app_name:
                        last_app = app_name
                        self.orchestrator.process_event("app_opened", {"app_name": app_name})
                except Exception as e:
                    pass
