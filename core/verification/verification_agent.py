"""
VerificationAgent implementation in core.verification.
Maintains backward compatibility with core.verification.verification_agent while
connecting to the unified VerificationService.
"""
from core.verification.verification_service import VerificationService, verification_service

class VerificationAgent(VerificationService):
    """Alias/subclass for action-level and goal-level verification."""
    pass

verification_agent = verification_service

__all__ = ["VerificationAgent", "verification_agent"]
