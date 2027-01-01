import os
import sys

# Force AI models and cache to be stored on F: Drive instead of C: Drive
base_dir = os.path.dirname(os.path.abspath(__file__))
cache_dir = os.path.join(base_dir, ".cache")
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["KMP_BLOCKTIME"] = "0"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"
os.environ["TORCH_NUM_THREADS"] = "1"
os.environ["HF_HOME"] = os.path.join(cache_dir, "huggingface")
os.environ["HUGGINGFACE_HUB_CACHE"] = os.path.join(cache_dir, "huggingface")
os.environ["TORCH_HOME"] = os.path.join(cache_dir, "torch")
os.environ["EASYOCR_MODULE_PATH"] = os.path.join(cache_dir, "easyocr")
os.environ["SENTENCE_TRANSFORMERS_HOME"] = os.path.join(cache_dir, "sentence_transformers")

# Set UGI process priority so Windows OS and other apps never lag
try:
    import psutil
    p = psutil.Process()
    p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
except Exception:
    pass

import threading
import time
from logs.logger import logger
from memory.db_manager import db
from core.config import settings
import plugins.home_assistant_plugin


def start_dashboard():
    import uvicorn
    from fastapi import FastAPI
    from admin_panel.server import admin_router
    import socketio

    # Create FastAPI app
    app = FastAPI(title="UGI Admin Panel")
    from admin_panel.server import admin_auth_middleware
    app.middleware("http")(admin_auth_middleware)
    app.include_router(admin_router)
    
    from fastapi.staticfiles import StaticFiles
    import os
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin_panel", "static")
    assets_dir = os.path.join(static_dir, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    # We create a generic ASGI app for socketio if needed, but admin_router already defines websocket routes native to FastAPI.
    logger.info("Starting Admin Dashboard on 127.0.0.1:5000...")
    uvicorn.run(app, host='127.0.0.1', port=5000, log_level="error", log_config=None)

def start_voice_system():
    from core.voice.voice_coordinator import voice_coordinator
    logger.info("Starting Voice System...")
    voice_coordinator.start()

def main():
    logger.info("=========================================")
    logger.info("   UGI (Ultimate Gujarati Intelligence)  ")
    logger.info("             System Booting...           ")
    logger.info("=========================================")

    # 1. Init Database
    db._ensure_initialized()
    logger.info("Database initialized.")

    # 2. Init Security & Monitoring
    from core.monitoring.system_monitor import system_monitor
    from core.security.security_manager import security_manager
    from core.security.emergency_stop import emergency_stop
    # Enable admin mode by default for testing, ideally controlled via UI
    security_manager.set_admin_mode(True)

    # 3. Start Dashboard in Background
    dashboard_thread = threading.Thread(target=start_dashboard, daemon=True)
    dashboard_thread.start()

    # 4. Start Voice System in Background
    voice_thread = threading.Thread(target=start_voice_system, daemon=True)
    voice_thread.start()
    
    # 4a. Start LiveKit (F.R.I.D.A.Y.) Agent
    def run_livekit_worker():
        from core.voice.livekit_agent import start_livekit_agent
        start_livekit_agent()
        
    if settings.get("LIVEKIT_URL") and settings.get("LIVEKIT_API_KEY"):
        livekit_thread = threading.Thread(target=run_livekit_worker, daemon=True)
        livekit_thread.start()
        logger.info("F.R.I.D.A.Y. Real-time Voice Engine started.")

    # 4b. Start Cloud Client in Background
    if settings.get("UGI_CLOUD_URL") and settings.get("UGI_CLOUD_TOKEN"):
        try:
            from core.cloud.client import start_cloud_client
            from core.cloud.sync import start_cloud_sync
            
            # 1. Start Real-time WebSocket Control
            cloud_thread = threading.Thread(target=start_cloud_client, daemon=True)
            cloud_thread.start()
            logger.info("Cloud Real-Time Control Client started.")
            
            # 2. Start Background Data Sync
            start_cloud_sync()
            logger.info("Cloud Memory Sync Client started.")
        except Exception as e:
            logger.error(f"Failed to start Cloud Sync Clients: {e}")

    # 4c. Start Telegram Remote Controller
    try:
        import core.tools.ppt_exporter
        import core.tools.pdf_compiler
        from core.communication.telegram_controller import telegram_controller
        telegram_controller.start()
    except Exception as e:
        logger.error(f"Failed to start Telegram Remote Controller: {e}")

    logger.info("UGI is fully ONLINE. Press Ctrl+Alt+Space to emergency stop.")
    
    # 5. Main Event Loop
    import asyncio
    
    async def async_main_loop():
        # Boot Agentic OS (Central Brain)
        from core.orchestrator import orchestrator
        from core.voice.tts_engine import tts_engine
        
        logger.info("Starting Central AI Orchestrator...")
        await orchestrator.start()
        await tts_engine.start()
        
        try:
            while True:
                await asyncio.sleep(1)
        except asyncio.CancelledError:
            pass
        finally:
            logger.info("Shutting down Orchestrator...")
            await orchestrator.stop()

    try:
        asyncio.run(async_main_loop())
    except KeyboardInterrupt:
        logger.info("Shutting down UGI...")

if __name__ == "__main__":
    main()
