"""
UGI AI - Unified API Gateway Architecture
Provides a central FastAPI application factory capable of mounting:
- Admin Dashboard Router (Port 5000 / Web UI)
- Mobile App Server (Port 8000 / Flutter Client & WebSockets)
- PC Control API (Direct automation endpoints)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from logs.logger import logger

def create_api_gateway() -> FastAPI:
    """
    Creates the unified API gateway application containing all system endpoints.
    """
    app = FastAPI(
        title="UGI AI Unified API Gateway",
        description="Centralized REST and WebSocket API for Desktop, Mobile, and Web clients.",
        version="2.0.0"
    )

    # Global CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 1. Mount Admin Panel Router
    try:
        from admin_panel.server import admin_router
        app.include_router(admin_router, prefix="/admin", tags=["Admin Panel"])
        logger.info("[APIGateway] Mounted Admin Panel router at /admin")
    except Exception as e:
        logger.warning(f"[APIGateway] Could not mount Admin Panel router: {e}")

    # 2. Mount Mobile Server
    try:
        from mobile.server import app as mobile_subapp
        app.mount("/mobile", mobile_subapp)
        logger.info("[APIGateway] Mounted Mobile sub-application at /mobile")
    except Exception as e:
        logger.warning(f"[APIGateway] Could not mount Mobile app: {e}")

    @app.get("/health")
    async def health():
        return {
            "status": "online",
            "service": "UGI AI Gateway",
            "version": "2.0.0"
        }

    return app

gateway_app = create_api_gateway()

