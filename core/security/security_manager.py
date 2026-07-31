from logs.logger import logger
from memory.db_manager import db
from core.security.approval_dialog import ApprovalDialog
from core.security.cloud_alerts import send_security_alert

class SecurityManager:
    def __init__(self):
        self.admin_mode_enabled = False
        
        # Blacklisted commands (Never execute)
        self.blacklist = ["rm -rf", "format", "del /s", "mkfs"]
        
        # Sensitive actions (Require GUI Approval)
        self.sensitive_prefixes = ["del ", "rm ", "erase ", "format", "shutdown", "restart"]

    def set_admin_mode(self, enabled: bool):
        self.admin_mode_enabled = enabled
        logger.info(f"[SecurityManager] Admin Mode set to: {enabled}")
        db.log_event("SECURITY", f"Admin Mode changed to {enabled}")

    def check_command(self, command: str) -> bool:
        """Validates a command before execution. Returns True if safe, False if blocked."""
        cmd_lower = command.lower()
        
        # 1. Check Blacklist (Always block)
        for bad in self.blacklist:
            if bad in cmd_lower:
                logger.warning(f"[SecurityManager] BLOCKED Blacklisted command: {command}")
                db.log_event("SECURITY_VIOLATION", f"Blocked blacklisted command: {command}")
                
                # Send push notification to cloud
                send_security_alert(
                    title="Critical Security Violation",
                    message=f"A blacklisted command was attempted and blocked: {command}",
                    level="critical"
                )
                return False

        # 2. Check Admin Mode
        if not self.admin_mode_enabled:
            # If not admin, block ALL sensitive commands instantly without prompting
            for sensitive in self.sensitive_prefixes:
                if cmd_lower.startswith(sensitive):
                    logger.warning(f"[SecurityManager] BLOCKED (Not Admin): {command}")
                    db.log_event("SECURITY_VIOLATION", f"Blocked sensitive command (Not Admin): {command}")
                    
                    send_security_alert(
                        title="Unauthorized Action Prevented",
                        message=f"A sensitive command was blocked because Admin Mode is OFF: {command}",
                        level="warning"
                    )
                    return False

        # 3. If Admin Mode is ON and command is sensitive, Ask for Approval
        for sensitive in self.sensitive_prefixes:
            if cmd_lower.startswith(sensitive):
                logger.warning(f"[SecurityManager] Prompting for approval: {command}")
                approved = ApprovalDialog.ask_approval(f"Terminal Command: {command}")
                if not approved:
                    logger.warning(f"[SecurityManager] USER DENIED Action: {command}")
                    db.log_event("SECURITY_DENIED", f"User manually denied action: {command}")
                    return False
                logger.info(f"[SecurityManager] USER APPROVED Action: {command}")
                db.log_event("SECURITY_APPROVED", f"User approved action: {command}")

        # Safe to execute
        return True

security_manager = SecurityManager()
