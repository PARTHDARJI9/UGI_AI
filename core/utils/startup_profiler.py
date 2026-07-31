import time
import os
from logs.logger import logger

class StartupProfiler:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(StartupProfiler, cls).__new__(cls)
            cls._instance.times = {}
            cls._instance.start_times = {}
            cls._instance.log_file = "startup_profile.log"
            # Clear previous log
            try:
                with open(cls._instance.log_file, "w", encoding="utf-8") as f:
                    f.write("--- UGI Startup Profile ---\n")
            except Exception as e:
                logger.error(f"Could not write to profiler log: {e}")
        return cls._instance

    def start(self, name: str):
        self.start_times[name] = time.perf_counter()

    def stop(self, name: str):
        if name in self.start_times:
            elapsed = time.perf_counter() - self.start_times[name]
            self.times[name] = elapsed
            msg = f"[Profiler] {name} took {elapsed:.4f} seconds"
            logger.info(msg)
            try:
                with open(self.log_file, "a", encoding="utf-8") as f:
                    f.write(msg + "\n")
            except Exception:
                pass
            return elapsed
        return 0.0

profiler = StartupProfiler()
