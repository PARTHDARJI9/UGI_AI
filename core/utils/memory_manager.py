import gc
import ctypes
import os
import psutil
from logs.logger import logger

class MemoryManager:
    @staticmethod
    def aggressive_cleanup():
        """Forces garbage collection and tells Windows OS to reclaim unused physical RAM."""
        try:
            # 1. Python level Garbage Collection
            collected = gc.collect()
            
            # 2. Windows-specific physical memory trimming (reduces working set size)
            if os.name == 'nt':
                # Asks Windows to swap out unused pages to disk, vastly reducing visual RAM footprint in Task Manager
                ctypes.windll.psapi.EmptyWorkingSet(ctypes.windll.kernel32.GetCurrentProcess())
                
            logger.info(f"Memory cleanup performed. GC collected {collected} objects.")
        except Exception as e:
            logger.error(f"Failed to perform memory cleanup: {e}")
