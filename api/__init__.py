"""
UGI AI - Unified API Architecture
Exposes the centralized API Gateway and individual subsystem servers.
"""

from api.gateway import create_api_gateway, gateway_app
from api.mobile_server import app as mobile_app

__all__ = [
    "create_api_gateway",
    "gateway_app",
    "mobile_app",
]

