from enum import Enum
import logging
import threading
import uuid

logger = logging.getLogger("ugi_core.tool_manager.permissions")

class RiskLevel(Enum):
    SAFE = 0
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4

# Centralized Allowlist for commands that never need confirmation
SAFE_COMMAND_ALLOWLIST = [
    "volumeup", 
    "volumedown", 
    "volumemute",
    "explorer",
    "start chrome",
    "code",
    "(Get-ChildItem -Path $env:USERPROFILE\\Desktop -Directory).Count"
]

class PermissionSystem:
    """
    Manages permissions for tools based on their risk level.
    """
    def __init__(self, state_manager=None):
        self.state_manager = state_manager
        self._pending_requests = {}
        self._bridge_callback = None
        self._lock = threading.Lock()
        
    def set_bridge_callback(self, callback):
        self._bridge_callback = callback
        
    def requires_approval(self, risk_level: RiskLevel) -> bool:
        """
        Determines if an action requires explicit user approval based on security settings.
        By default, HIGH and CRITICAL require approval.
        """
        return risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        
    def request_approval(self, tool_name: str, payload: dict, risk_level: RiskLevel) -> bool:
        pass # deprecated

    def request_sync_approval(self, command: str, risk_level: str = "HIGH", timeout: int = 60) -> bool:
        """
        Synchronously blocks the calling thread and asks the Dashboard UI for permission.
        """
        req_id = str(uuid.uuid4())
        event = threading.Event()
        
        with self._lock:
            self._pending_requests[req_id] = {
                "event": event,
                "approved": False
            }
            
        logger.warning(f"[PermissionSystem] Blocking thread for user approval: {command}")
        
        # Notify UI (Dashboard)
        if self._bridge_callback:
            self._bridge_callback(req_id, command, risk_level)
            
        # Wait for the UI to resolve the event
        event.wait(timeout=timeout)
        
        with self._lock:
            result = self._pending_requests.pop(req_id, {}).get("approved", False)
            
        return result

    def resolve_approval(self, req_id: str, approved: bool):
        with self._lock:
            if req_id in self._pending_requests:
                self._pending_requests[req_id]["approved"] = approved
                self._pending_requests[req_id]["event"].set()

permission_system = PermissionSystem()
