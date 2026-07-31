import psutil
import threading
import time
from logs.logger import logger

class PerformanceProfiler:
    def __init__(self):
        self._running = False
        self._thread = None
        self.process = psutil.Process()

    def start(self, interval=5.0):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, args=(interval,), daemon=True)
        self._thread.start()
        logger.info("Performance profiler started.")

    def stop(self):
        self._running = False
        
    def _monitor_loop(self, interval):
        # Initial call to set baseline for CPU %
        self.process.cpu_percent(interval=None)
        time.sleep(0.5)
        
        while self._running:
            try:
                cpu = self.process.cpu_percent(interval=None)
                ram_mb = self.process.memory_info().rss / (1024 * 1024)
                
                if cpu > 15.0 or ram_mb > 600:
                    logger.warning(f"[PROFILER] HIGH USAGE SPIKE -> CPU: {cpu:.1f}% | RAM: {ram_mb:.1f} MB")
                else:
                    logger.debug(f"[PROFILER] CPU: {cpu:.1f}% | RAM: {ram_mb:.1f} MB")
            except Exception:
                pass
            time.sleep(interval)
