"""
UGI AI - Unified Verification Architecture
Provides task validation, agent output verification, action execution checks,
heuristics and LLM verification, and verification reporting.
"""

from core.verification.verification_service import VerificationService, verification_service
from core.verification.verification_agent import VerificationAgent, verification_agent

__all__ = [
    "VerificationService",
    "verification_service",
    "VerificationAgent",
    "verification_agent",
]
