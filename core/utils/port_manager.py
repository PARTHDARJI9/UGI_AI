import psutil
import os
import signal
from logs.logger import logger

def free_port(port: int):
    """
    Finds and aggressively terminates any process listening on the specified port.
    Prevents 'WinError 10048: Address already in use' on restart.
    """
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            for conn in proc.connections(kind='inet'):
                if conn.laddr.port == port and conn.status == 'LISTEN':
                    pid = proc.info['pid']
                    name = proc.info['name']
                    # Don't kill ourselves by accident
                    if pid != os.getpid():
                        logger.warning(f"[PortManager] Port {port} is blocked by {name} (PID: {pid}). Terminating...")
                        try:
                            p = psutil.Process(pid)
                            p.kill()
                            p.wait(timeout=2)
                        except (psutil.NoSuchProcess, psutil.TimeoutExpired):
                            pass
                        logger.info(f"[PortManager] Successfully freed port {port}.")
        except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
            pass
