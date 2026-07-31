import sys
import os
import traceback

# Fix for pythonw.exe crash when stdout/stderr is None
sys.stdout = open("ugi_stdout.log", "w", encoding="utf-8")
sys.stderr = open("ugi_stderr.log", "w", encoding="utf-8")

import traceback

def global_exception_handler(exctype, value, tb):
    with open("fatal_crash.log", "w", encoding="utf-8") as f:
        traceback.print_exception(exctype, value, tb, file=f)
sys.excepthook = global_exception_handler

# Fast startup audio removed as per user request

# Fix for 100% CPU Usage caused by OpenMP spin-waiting (Faster-Whisper / CTranslate2)
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["KMP_BLOCKTIME"] = "0"
os.environ["MKL_NUM_THREADS"] = "1"

import signal
import threading
import time
import argparse
from PySide6.QtWidgets import QApplication

# Ensure root is in Python Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from logs.logger import logger

# Disable Proxy for QtWebEngine to prevent antivirus/system proxies from blocking localhost
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-proxy-server"

class UGILauncher:
    """Robust application lifecycle manager for UGI AI Lite Pro."""
    
    def __init__(self):
        self.parse_args()
        self.app = None
        self.window = None
        self._pipeline_started = False

    def parse_args(self):
        parser = argparse.ArgumentParser(description="UGI AI Lite Pro Launcher")
        parser.add_argument('--silent', action='store_true', help="Start minimized in system tray")
        parser.add_argument('--setup-startup', action='store_true', help="Register in Windows registry for auto-start")
        self.args = parser.parse_args()

    def start(self):
        if self.args.setup_startup:
            from startup.windows_startup import enable_auto_start
            enable_auto_start()
            logger.info("Startup registered. Exiting.")
            sys.exit(0)

        logger.info("Initializing UGI AI Lite Pro Launcher...")
        
        # --- API KEY CHECK ---
        from dotenv import load_dotenv
        load_dotenv('.env')
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key or len(api_key) < 20:
            logger.warning("\n" + "="*70)
            logger.warning("🚨 CRITICAL WARNING: OPENAI_API_KEY is missing or invalid in .env file! 🚨")
            logger.warning("Please add your OpenAI API Key to the .env file to enable the AI Brain.")
            logger.warning("Without it, the AI will fail to generate intelligent responses.")
            logger.warning("="*70 + "\n")
        # ---------------------
        
        # 1. Start PyQt6 UI on Main Thread
        from core.utils.startup_profiler import profiler
        profiler.start("UI Initialization")
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        self.app.aboutToQuit.connect(self.shutdown)
        
        # Handle Ctrl+C properly via Python signal
        signal.signal(signal.SIGINT, self.handle_sigint)

        from ui.main_window import MainWindow
        from ui.orb_indicator import OrbIndicator
        
        self.window = MainWindow()
        self.orb = OrbIndicator()
        
        profiler.stop("UI Initialization")
        
        # Welcome voice announcement is handled dynamically by PipelineManager now.

        # Let the UI draw first, then start heavy stuff
        from PySide6.QtCore import QTimer
        QTimer.singleShot(100, self.delayed_startup)

        # Block main thread with UI event loop
        sys.exit(self.app.exec())

    def delayed_startup(self):
        # Play immediate feedback sound so user knows it started quickly
        import threading
        import os
        if os.path.exists("loading.mp3"):
            def play_start_sound():
                try:
                    import pygame
                    if not pygame.mixer.get_init():
                        pygame.mixer.init()
                    pygame.mixer.music.load("loading.mp3")
                    pygame.mixer.music.play()
                except Exception:
                    pass
            threading.Thread(target=play_start_sound, daemon=True).start()

        from ui.tray_manager import AdvancedTrayManager
        from ui.hotkey_manager import HotkeyManager
        
        # Start UI utilities immediately so hotkeys work before heavy ML models load
        self.tray_manager = AdvancedTrayManager(self.window, None)
        self.hotkeys = HotkeyManager(self.window)
        # Hotkey and Tray initialization
        from startup.windows_startup import enable_auto_start
        enable_auto_start()

        # Init shutdown manager hook
        from core.shutdown_manager import shutdown_manager
        shutdown_manager.register_hotkeys(self.hotkeys)
        self.hotkeys.start()

        if not self.args.silent:
            self.window.show_window()
        else:
            logger.info("Starting in silent mode (Tray only)")
            self.window.hide_window()
            
        # Load Heavy ML Models in a background thread to prevent UI freezing (Only Once)
        if not self._pipeline_started:
            self._pipeline_started = True
            
            # Delay the background thread by 1500ms to allow the UI to fully render
            # and animations to complete, preventing GIL locks from freezing the UI.
            from PySide6.QtCore import QTimer
            QTimer.singleShot(1500, lambda: threading.Thread(target=self._init_pipeline_bg, daemon=True).start())

    def _init_pipeline_bg(self):
        from core.utils.startup_profiler import profiler
        profiler.start("Pipeline Initialization")
        from core.pipeline.pipeline_manager import PipelineManager
        from core.shutdown_manager import shutdown_manager
        
        logger.info("Starting AI Pipeline in Background...")
        pipeline = PipelineManager(ui_window=self.window, orb_indicator=self.orb)
        self.window.pipeline_manager = pipeline
        self.tray_manager.pipeline = pipeline
        shutdown_manager.register_pipeline(pipeline)
        
        pipeline.start()
        profiler.stop("Pipeline Initialization")

        self.start_mobile_api(pipeline)
        self.start_digital_human_api()
        
        logger.info("System Initialized successfully. Ready.")

    def start_mobile_api(self, pipeline):
        from mobile.dependencies import APIDependencies
        from mobile.server import app as mobile_app, manager as mobile_manager
        import uvicorn
        import threading
        from core.shutdown_manager import shutdown_manager
        
        logger.info("Starting Mobile API Server...")
        APIDependencies.set_pipeline_manager(pipeline)
        APIDependencies.set_state_manager(pipeline.state_manager)

        # Broadcast state changes
        def on_state_change(new_state):
            try:
                mobile_manager.sync_broadcast_state(new_state.name)
            except Exception as e:
                logger.error(f"State broadcast error: {e}")

        pipeline.state_manager.register_callback(on_state_change)

        # Auto-detect free port
        import socket
        def find_free_port(start_port=8082, max_port=8100):
            for port in range(start_port, max_port):
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    if s.connect_ex(('127.0.0.1', port)) != 0 and s.connect_ex(('0.0.0.0', port)) != 0:
                        return port
            return start_port

        free_port = find_free_port()
        logger.info(f"Binding Mobile API Server to port {free_port}")
        
        self.tray_manager.api_port = free_port
        import mobile.server
        mobile.server.ACTIVE_PORT = free_port

        # Use uvicorn.Server for graceful shutdown control
        config = uvicorn.Config(app=mobile_app, host="0.0.0.0", port=free_port, log_level="error")
        api_server = uvicorn.Server(config)
        shutdown_manager.register_api_server(api_server)
        
        api_thread = threading.Thread(target=api_server.run, daemon=True)
        api_thread.start()

    def start_digital_human_api(self):
        from digital_human.server import app as dh_app
        import uvicorn
        import threading
        from core.shutdown_manager import shutdown_manager
        
        logger.info("Starting Digital Human Server on port 8085...")
        config = uvicorn.Config(app=dh_app, host="0.0.0.0", port=8085, log_level="error")
        dh_server = uvicorn.Server(config)
        shutdown_manager.register_api_server(dh_server)
        
        dh_thread = threading.Thread(target=dh_server.run, daemon=True)
        dh_thread.start()
        
        # Give the server time to fully bind, then reload the web UI
        import time
        import urllib.request
        def delayed_reload():
            print("======== DELAYED RELOAD THREAD STARTED ========")
            # Poll the server until it's ready, to load the avatar as quickly as possible
            for _ in range(30):
                try:
                    urllib.request.urlopen("http://127.0.0.1:8085/", timeout=1)
                    break
                except Exception:
                    time.sleep(0.5)
            print("======== EMITTING RELOAD SIGNAL NOW ========")
            try:
                self.window.reload_dh_signal.emit()
                print("======== SIGNAL EMITTED SUCCESSFULLY ========")
            except Exception as e:
                print(f"======== SIGNAL EMIT FAILED: {e} ========")
                
        threading.Thread(target=delayed_reload, daemon=True).start()

    def handle_sigint(self, signum, frame):
        """Catch Ctrl+C to trigger clean shutdown."""
        logger.info("Ctrl+C detected. Initiating shutdown...")
        self.app.quit() # This triggers aboutToQuit -> self.shutdown()

    def shutdown(self):
        from core.shutdown_manager import shutdown_manager
        shutdown_manager.shutdown()

if __name__ == "__main__":
    launcher = UGILauncher()
    launcher.start()
