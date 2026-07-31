import threading
import time
from logs.logger import logger
from memory.db_manager import db
from core.config import settings

def start_dashboard():
    from admin_panel.server import app, socketio
    logger.info("Starting Admin Dashboard on port 5000...")
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, use_reloader=False)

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

    logger.info("UGI is fully ONLINE. Press Ctrl+Alt+Space to emergency stop.")
    
    # 5. Main Event Loop
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down UGI...")

if __name__ == "__main__":
    main()
