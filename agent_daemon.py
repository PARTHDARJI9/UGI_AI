import time
import sys
import os
from logs.logger import logger
from core.orchestrator import orchestrator
from automation.system_events import SystemEventMonitor

def run_daemon():
    """
    PHASE 9: PC Always-On Agent
    Runs UGI silently in the background, listening to events and hosting the Mobile WebSocket.
    """
    logger.info("Starting UGI AI Agent Daemon (Background Mode)...")
    
    # 1. Start System Event Monitor
    monitor = SystemEventMonitor(orchestrator)
    monitor.start()
    
    # 2. Start Mobile Server (FastAPI with WebSocket) in a separate thread/process
    try:
        import uvicorn
        from api.mobile_server import app
        import api.mobile_server as ms
        ms.orchestrator = orchestrator # Inject the Central Brain
        
        import threading
        server_thread = threading.Thread(
            target=uvicorn.run, 
            args=(app,), 
            kwargs={"host": "0.0.0.0", "port": 8000, "log_level": "error"},
            daemon=True
        )
        server_thread.start()
        logger.info("Mobile Remote Server started on port 8000")
    except Exception as e:
        logger.error(f"Failed to start mobile server: {e}")
        
    logger.info("UGI Background Daemon is fully active.")
    
    # Keep alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Daemon stopping...")
        monitor.stop()

if __name__ == "__main__":
    run_daemon()
