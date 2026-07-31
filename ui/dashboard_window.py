import os
import psutil
from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QWidget
from PySide6.QtCore import Qt, QObject, Slot, Signal, QTimer, QUrl
from PySide6.QtGui import QIcon
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebChannel import QWebChannel

class DashboardBridge(QObject):
    # Signals to send to JS
    stats_updated = Signal(int, float, int, int) # cpu, ram_gb, disk_pct, load_pct
    network_battery_updated = Signal(float, float, int) # dl_speed_mb, ul_speed_mb, battery_pct
    state_changed = Signal(str)
    persona_changed = Signal(str) # NORMAL, STEALTH, etc.
    chat_message_received = Signal(str, str) # sender, text
    terminal_log_received = Signal(str)
    mobile_pairing_url_received = Signal(str)
    mobile_connection_info_received = Signal(str, str)

    def __init__(self, pipeline_manager=None, parent=None, main_window=None):
        super().__init__(parent)
        self.pipeline_manager = pipeline_manager
        self.main_window = main_window

    @Slot(str)
    def receive_text_command(self, text):
        if self.pipeline_manager:
            # We add it to the chat in JS automatically, now process it in python
            self.pipeline_manager.process_text_command(text)
            
    @Slot(str)
    def execute_quick_action(self, action):
        if action == "MUTE":
            if hasattr(self.pipeline_manager, 'wakeword'):
                self.pipeline_manager.wakeword.stop()
                self.terminal_log_received.emit("[SYSTEM] Microphone muted.")
        elif action == "LOCK":
            import ctypes
            ctypes.windll.user32.LockWorkStation()
            self.terminal_log_received.emit("[SECURITY] Workstation locked.")
        elif action == "CLEAR":
            from core.utils.memory_manager import MemoryManager
            MemoryManager.aggressive_cleanup()
            self.terminal_log_received.emit("[SYSTEM] Memory cache cleared.")
        elif action == "STOP":
            from core.pipeline.state_manager import AssistantState
            if self.pipeline_manager:
                self.pipeline_manager.state_manager.transition_to(AssistantState.IDLE)
                self.terminal_log_received.emit("[SYSTEM] Operation halted manually.")
        elif action == "ORB":
            if self.main_window:
                self.main_window.toggle_interface(target="TOGGLE_DEFAULT")
                self.terminal_log_received.emit("[SYSTEM] Switching to ORB interface...")
                
    @Slot(str)
    def spawn_agent(self, task):
        self.terminal_log_received.emit(f"[AGENT] Spawning background agent for task: '{task}'")
        if hasattr(self.pipeline_manager, 'spawn_background_agent'):
            self.pipeline_manager.spawn_background_agent(task)
        else:
            self.terminal_log_received.emit("[ERROR] Pipeline manager does not support background agents yet.")
                
    @Slot()
    def request_mobile_pairing_url(self):
        import socket
        from mobile.server import ACTIVE_PORT, AUTH_PIN
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except Exception:
            local_ip = "127.0.0.1"
            
        port = ACTIVE_PORT if ACTIVE_PORT else 8080
        url = f"http://{local_ip}:{port}/?pin={AUTH_PIN}"
        self.terminal_log_received.emit(f"[NETWORK] Generating pairing URL: {url}")
        self.mobile_pairing_url_received.emit(url)

    @Slot()
    def request_mobile_connection_info(self):
        import socket
        from mobile.server import ACTIVE_PORT, AUTH_PIN
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
        except Exception:
            local_ip = "127.0.0.1"
            
        port = ACTIVE_PORT if ACTIVE_PORT else 8082
        self.mobile_connection_info_received.emit(f"{local_ip}:{port}", str(AUTH_PIN))

    @Slot()
    def open_avatar_url(self):
        self.terminal_log_received.emit("[SYSTEM] Switching to Holographic Avatar...")
        if self.main_window:
            self.main_window.toggle_interface(target="DASH_OR_DEFAULT")

class DashboardWindow(QMainWindow):
    # Thread-safe internal signals
    internal_chat_signal = Signal(str, str)
    internal_state_signal = Signal(str)
    internal_persona_signal = Signal(str)

    def __init__(self, pipeline_manager=None, main_window=None):
        super().__init__()
        self.setWindowTitle("UGI Dashboard Pro")
        icon_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "avatar_base.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        self.resize(1000, 600)
        self.pipeline_manager = pipeline_manager
        self.main_window = main_window
        
        # Bridge
        self.bridge = DashboardBridge(pipeline_manager=pipeline_manager, parent=self, main_window=main_window)
        
        # Safe Signal Connections
        self.internal_chat_signal.connect(self._safe_send_chat, Qt.QueuedConnection)
        self.internal_state_signal.connect(self._safe_set_state, Qt.QueuedConnection)
        self.internal_persona_signal.connect(self._safe_set_persona, Qt.QueuedConnection)
        
        # Register for Persona updates
        if self.pipeline_manager and hasattr(self.pipeline_manager, 'state_manager'):
            self.pipeline_manager.state_manager.register_persona_callback(self.on_persona_changed)
            
        # Transparent background for the main window framing
        self.setStyleSheet("background-color: #050a10;")

        # Set up Web Engine View
        self.web_view = QWebEngineView(self)
        
        # Set up Web Channel Bridge
        self.channel = QWebChannel()
        self.channel.registerObject("backend", self.bridge)
        self.web_view.page().setWebChannel(self.channel)

        # Load HTML
        html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard", "index.html")
        self.web_view.setUrl(QUrl.fromLocalFile(html_path))

        self.setCentralWidget(self.web_view)

        # Telemetry State
        self.last_net_io = psutil.net_io_counters()
        self.stats_timer = QTimer(self)
        self.stats_timer.timeout.connect(self.update_telemetry)
        self.stats_timer.start(2000) # Every 2 seconds
        
        # Simulated Terminal Logs for hacker feel
        self.log_timer = QTimer(self)
        self.log_timer.timeout.connect(self.push_simulated_log)
        self.log_timer.start(5000)

    def push_simulated_log(self):
        import random
        logs = [
            "Scanning security protocols...",
            "Validating memory integrity...",
            "Synchronizing with orbital servers...",
            "Checking local network stability...",
            "Running background diagnostics...",
            "Bypassing quantum encryption layer...",
            "Optimizing neural pathways..."
        ]
        self.bridge.terminal_log_received.emit("[BACKGROUND] " + random.choice(logs))

    def update_telemetry(self):
        cpu = int(psutil.cpu_percent(interval=None))
        
        mem = psutil.virtual_memory()
        ram_gb = round((mem.total - mem.available) / (1024**3), 1)
        
        disk = int(psutil.disk_usage('/').percent)
        
        # Fake "load" metric based on cpu + ram combo
        load = int((cpu + mem.percent) / 2)
        
        self.bridge.stats_updated.emit(cpu, ram_gb, disk, load)
        
        # Network Speed
        net_io = psutil.net_io_counters()
        dl_speed = (net_io.bytes_recv - self.last_net_io.bytes_recv) / 1024 / 1024 / 2 # MB/s
        ul_speed = (net_io.bytes_sent - self.last_net_io.bytes_sent) / 1024 / 1024 / 2 # MB/s
        self.last_net_io = net_io
        
        # Battery
        battery = psutil.sensors_battery()
        batt_pct = battery.percent if battery else 100
        
        self.bridge.network_battery_updated.emit(round(dl_speed, 2), round(ul_speed, 2), int(batt_pct))

    def on_state_changed(self, state):
        from core.pipeline.state_manager import AssistantState
        state_name = "IDLE"
        if state == AssistantState.LISTENING: state_name = "LISTENING"
        elif state == AssistantState.THINKING: state_name = "THINKING"
        elif state == AssistantState.SPEAKING: state_name = "SPEAKING"
        
        # Emit thread-safe
        self.internal_state_signal.emit(state_name)
        
    def _safe_set_state(self, state_name):
        self.bridge.state_changed.emit(state_name)
        
    def on_persona_changed(self, persona_mode):
        self.internal_persona_signal.emit(persona_mode.name)
        
    def _safe_set_persona(self, p_name):
        self.bridge.persona_changed.emit(p_name)

    def send_chat_message(self, sender, text):
        self.internal_chat_signal.emit(sender, text)
        
    def _safe_send_chat(self, sender, text):
        self.bridge.chat_message_received.emit(sender, text)
        
    def closeEvent(self, event):
        self.stats_timer.stop()
        self.log_timer.stop()
        super().closeEvent(event)
