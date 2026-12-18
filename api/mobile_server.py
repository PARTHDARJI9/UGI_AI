"""
API Bridge for Mobile Server
Routes requests to the authentic full-featured mobile.server application.
Maintains backward compatibility for agent_daemon.py and legacy remote callers.
"""

from mobile.server import app, manager, ACTIVE_PORT
from logs.logger import logger

# Backward compatibility references
pipeline = None
orchestrator = None

def start_mobile_server(pipeline_manager=None, host="0.0.0.0", port=8000):
    """Starts the full mobile server with uvicorn."""
    import uvicorn
    logger.info(f"Starting UGI Mobile Server on {host}:{port}...")
    uvicorn.run(app, host=host, port=port, log_level="error")

__all__ = [
    "app",
    "manager",
    "ACTIVE_PORT",
    "start_mobile_server",
]
