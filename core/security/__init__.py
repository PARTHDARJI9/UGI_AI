"""
UGI AI - Unified Security System Architecture
Provides Authentication (JWT), Authorization & Risk Controls (SecurityManager),
Encrypted Secret Management (VaultManager), Intrusion Detection (SentryManager),
Emergency Stop, and Security Cloud Alerts.
"""

from core.security.security_manager import SecurityManager, security_manager
from core.security.auth_manager import AuthManager
from core.security.sentry_mode import SentryManager
from core.security.vault import VaultManager, vault_manager
from core.security.emergency_stop import EmergencyStop, emergency_stop
from core.security.cloud_alerts import send_security_alert
from core.security.approval_dialog import ApprovalDialog

# Convenience aliases
auth_manager = AuthManager
sentry_manager = SentryManager

__all__ = [
    "SecurityManager",
    "security_manager",
    "AuthManager",
    "auth_manager",
    "SentryManager",
    "sentry_manager",
    "VaultManager",
    "vault_manager",
    "EmergencyStop",
    "emergency_stop",
    "send_security_alert",
    "ApprovalDialog",
]
