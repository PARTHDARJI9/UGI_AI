import sys
import os
import traceback
import io
import psutil
from core.utils.port_manager import free_port

class SafeStream(io.StringIO):
    def isatty(self):
        return False
    def write(self, s):
        pass
    def flush(self):
        pass

def _ensure_safe_stream(stream):
    if stream is None or not hasattr(stream, 'isatty'):
        return SafeStream()
    try:
        stream.isatty()
        stream.flush()
        return stream
    except Exception:
        return SafeStream()

sys.stdout = _ensure_safe_stream(sys.stdout)
sys.stderr = _ensure_safe_stream(sys.stderr)

def global_exception_handler(exctype, value, tb):
    with open("fatal_crash.log", "w", encoding="utf-8") as f:
        traceback.print_exception(exctype, value, tb, file=f)
    print("FATAL CRASH:", exctype, value)
    traceback.print_exception(exctype, value, tb)
sys.excepthook = global_exception_handler

# Fast startup audio removed as per user request

# Fix for 100% CPU Usage caused by OpenMP / PyTorch / NumPy spin-waiting
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["KMP_BLOCKTIME"] = "0"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"
os.environ["TORCH_NUM_THREADS"] = "1"

# Force AI models and cache to be stored on F: Drive instead of C: Drive
base_dir = os.path.dirname(os.path.abspath(__file__))
cache_dir = os.path.join(base_dir, ".cache")
os.environ["HF_HOME"] = os.path.join(cache_dir, "huggingface")
os.environ["HUGGINGFACE_HUB_CACHE"] = os.path.join(cache_dir, "huggingface")
os.environ["TORCH_HOME"] = os.path.join(cache_dir, "torch")
os.environ["EASYOCR_MODULE_PATH"] = os.path.join(cache_dir, "easyocr")
os.environ["SENTENCE_TRANSFORMERS_HOME"] = os.path.join(cache_dir, "sentence_transformers")

# Keep normal process priority so real-time UI and Air Control stay smooth
try:
    import psutil
    p = psutil.Process()
    p.nice(psutil.NORMAL_PRIORITY_CLASS)
except Exception:
    pass
except Exception:
    pass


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
        self._pipeline_started = False
        self._admin_api_started = False
        try:
            self.start_admin_api(None)
        except Exception as e:
            print(f"[ERROR] Admin API init error: {e}", flush=True)
        self.app = None
        self.window = None

    def parse_args(self):
        parser = argparse.ArgumentParser(description="UGI AI Lite Pro Launcher")
        parser.add_argument('--silent', action='store_true', help="Start minimized in system tray")
        parser.add_argument('--setup-startup', action='store_true', help="Register in Windows registry for auto-start")
        self.args = parser.parse_args()

    def start(self):
        # Ensure ports are free from dangling zombie processes before starting
        print("[DEBUG] Cleaning up old ports to prevent WinError 10048...")
        free_port(5000) # Admin panel
        free_port(8083) # Mobile server
        free_port(8085) # Digital Human server

        print("[DEBUG] Ensuring old background servers are terminated...")
        for proc in psutil.process_iter(['name', 'cmdline']):
            try:
                if proc.info['cmdline'] and any("python" in arg.lower() for arg in proc.info['cmdline']):
                    if any(script in " ".join(proc.info['cmdline']) for script in ["server.py", "uvicorn"]):
                        proc.terminate()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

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
        
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QIcon
        QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)

        # Ensure Windows Taskbar uses UGI's custom 3D icon instead of Python's default icon
        if sys.platform == "win32":
            try:
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("UGI.AI.CommandCenter.2.0")
            except Exception:
                pass
        
        print("[DEBUG] Creating QApplication...", flush=True)
        self.app = QApplication(sys.argv)
        icon_file = os.path.join(base_dir, "assets", "ugi_cloud_3d.ico")
        if not os.path.exists(icon_file):
            icon_file = os.path.join(base_dir, "assets", "ugi_logo.png")
        if os.path.exists(icon_file):
            self.app.setWindowIcon(QIcon(icon_file))
        print("[DEBUG] QApplication created.", flush=True)
        self.app.setQuitOnLastWindowClosed(False)
        self.app.aboutToQuit.connect(self.shutdown)
        
        # Handle Ctrl+C properly via Python signal
        signal.signal(signal.SIGINT, self.handle_sigint)

        print("[DEBUG] Importing MainWindow and OrbIndicator...", flush=True)
        from ui.main_window import MainWindow
        from ui.orb_indicator import OrbIndicator
        
        print("[DEBUG] Initializing MainWindow...", flush=True)
        self.window = MainWindow()
        print("[DEBUG] Initializing OrbIndicator...", flush=True)
        self.orb = OrbIndicator()
        
        profiler.stop("UI Initialization")
        print("[DEBUG] UI Initialization Complete.", flush=True)
        
        # Welcome voice announcement is handled dynamically by PipelineManager now.

        # Run startup sequence and trigger background pipeline thread
        self.delayed_startup()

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

        # Init shutdown manager hook
        from core.shutdown_manager import shutdown_manager
        shutdown_manager.register_hotkeys(self.hotkeys)
        self.hotkeys.start()

        if not self.args.silent:
            # Open the UGI Command Center Dashboard on normal Desktop launch
            self.window.open_dashboard()
        else:
            logger.info("Starting in silent mode (Tray only)")
            self.window.hide_window()
            
        # Load Heavy ML Models in a background thread to prevent UI freezing (Only Once)
        if not self._pipeline_started:
            self._pipeline_started = True
            self._start_pipeline_thread()

    def _start_pipeline_thread(self):
        import threading
        threading.Thread(target=self._init_pipeline_bg, daemon=True).start()

    def _init_pipeline_bg(self):
        from core.utils.startup_profiler import profiler
        profiler.start("Pipeline Initialization")
        from core.pipeline.pipeline_manager import PipelineManager
        from core.shutdown_manager import shutdown_manager
        
        print("[DEBUG] Starting Admin API immediately...", flush=True)
        try:
            self.start_admin_api(None)
        except Exception as e:
            print(f"[ERROR] Failed to start Admin API server: {e}", flush=True)

        logger.info("Starting AI Pipeline in Background...")
        pipeline = PipelineManager(ui_window=self.window, orb_indicator=self.orb)
        self.window.pipeline_manager = pipeline
        if getattr(self.window, 'dashboard_window', None):
            self.window.dashboard_window.pipeline_manager = pipeline
            self.window.dashboard_window.bridge.pipeline_manager = pipeline
            if hasattr(pipeline, 'state_manager'):
                pipeline.state_manager.register_persona_callback(self.window.dashboard_window.on_persona_changed)
        self.tray_manager.pipeline = pipeline
        shutdown_manager.register_pipeline(pipeline)
        
        from admin_panel.server import set_pipeline_manager
        set_pipeline_manager(pipeline)

        pipeline.start()
        profiler.stop("Pipeline Initialization")

        try:
            self.start_mobile_api(pipeline)
        except Exception as e:
            logger.error(f"Failed to start Mobile API server: {e}", exc_info=True)

        try:
            self.start_digital_human_api()
        except Exception as e:
            logger.error(f"Failed to start Digital Human API server: {e}", exc_info=True)
        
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

        # Use uvicorn.Server for graceful shutdown control with log_config=None to prevent stdio crashes
        config = uvicorn.Config(app=mobile_app, host="0.0.0.0", port=free_port, log_level="error", log_config=None)
        api_server = uvicorn.Server(config)
        shutdown_manager.register_api_server(api_server)
        
        api_thread = threading.Thread(target=api_server.run, daemon=True)
        api_thread.start()

    def start_digital_human_api(self):
        from digital_human.server import app as dh_app
        import uvicorn
        import threading
        from core.shutdown_manager import shutdown_manager
        
        logger.info("Starting Digital Human Server on 127.0.0.1:8085...")
        config = uvicorn.Config(app=dh_app, host="127.0.0.1", port=8085, log_level="error", log_config=None)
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
            time.sleep(2.5) # Give FastAPI time to fully initialize routes and assets
            try:
                self.window.reload_dh_signal.emit()
                print("======== SIGNAL EMITTED SUCCESSFULLY ========")
            except Exception as e:
                print(f"======== SIGNAL EMIT FAILED: {e} ========")
                
        threading.Thread(target=delayed_reload, daemon=True).start()

    def start_admin_api(self, pipeline):
        if getattr(self, '_admin_api_started', False):
            if pipeline is not None:
                from admin_panel.server import set_pipeline_manager
                set_pipeline_manager(pipeline)
            return
        self._admin_api_started = True

        import threading
        from admin_panel.server import admin_router, set_pipeline_manager
        if pipeline is not None:
            set_pipeline_manager(pipeline)
        from fastapi import FastAPI
        from fastapi.staticfiles import StaticFiles
        import os
        import uvicorn
        from core.shutdown_manager import shutdown_manager
        
        logger.info("Starting Admin Dashboard on 127.0.0.1:5000...")
        app = FastAPI(title="UGI Admin Panel")
        from admin_panel.server import admin_auth_middleware
        app.middleware("http")(admin_auth_middleware)
        
        from fastapi.middleware.cors import CORSMiddleware
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://127.0.0.1:5000", "http://localhost:5000"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        app.include_router(admin_router)
        
        static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin_panel", "static")
        assets_dir = os.path.join(static_dir, "assets")
        if os.path.exists(assets_dir):
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
            
        config = uvicorn.Config(app=app, host="127.0.0.1", port=5000, log_level="error", log_config=None)
        admin_server = uvicorn.Server(config)
        shutdown_manager.register_api_server(admin_server)
        
        admin_thread = threading.Thread(target=admin_server.run, daemon=True)
        admin_thread.start()

    def handle_sigint(self, signum, frame):
        """Catch Ctrl+C to trigger clean shutdown."""
        logger.info("Ctrl+C detected. Initiating shutdown...")
        self.app.quit() # This triggers aboutToQuit -> self.shutdown()

    def shutdown(self):
        from core.shutdown_manager import shutdown_manager
        shutdown_manager.shutdown()
        os._exit(0)

if __name__ == "__main__":
    launcher = UGILauncher()
    launcher.start()
