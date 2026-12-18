import os
import sys
import math
import time
import socket
import ctypes
import threading
from datetime import datetime
from collections import deque

import psutil
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QProgressBar, QPlainTextEdit, QLineEdit,
    QFrame, QListWidget, QListWidgetItem, QSizePolicy
)
from PySide6.QtCore import Qt, QObject, Slot, Signal, QTimer, QEvent, QPointF
from PySide6.QtGui import (
    QIcon, QPixmap, QPainter, QColor, QPen, QBrush, QFont, QLinearGradient
)

from ui.dynamic_island import DynamicIslandWidget


# ==============================================================================
# NATIVE eDEX-UI CUSTOM WIDGETS (100% PURE PYTHON)
# ==============================================================================

STATE_COLORS = {
    "IDLE": "#00F0FF",
    "LISTENING": "#A855F7",
    "WAKE_DETECTED": "#A855F7",
    "HEARD": "#F59E0B",
    "PROCESSING": "#3B82F6",
    "THINKING": "#3B82F6",
    "EXECUTING": "#00F0FF",
    "SPEAKING": "#10B981",
    "WAITING_CONFIRMATION": "#F59E0B",
    "ERROR": "#EF4444",
}


class EdexPanel(QFrame):
    """eDEX-UI styled dark cyber panel with corner brackets and header bar."""

    def __init__(self, title: str, code: str, danger: bool = False, parent=None):
        super().__init__(parent)
        self.danger = danger
        self.setObjectName("EdexPanelDanger" if danger else "EdexPanel")
        self.setStyleSheet(
            f"""
            QFrame#{self.objectName()} {{
                background-color: rgba(7, 13, 22, 235);
                border: 1px solid {'rgba(239, 68, 68, 0.45)' if danger else 'rgba(0, 240, 255, 0.25)'};
            }}
            """
        )

        self.root_layout = QVBoxLayout(self)
        self.root_layout.setContentsMargins(1, 1, 1, 1)
        self.root_layout.setSpacing(0)

        header = QFrame()
        header.setFixedHeight(26)
        header.setStyleSheet(
            f"""
            background-color: {'rgba(239, 68, 68, 0.14)' if danger else 'rgba(0, 240, 255, 0.08)'};
            border-bottom: 1px solid {'rgba(239, 68, 68, 0.35)' if danger else 'rgba(0, 240, 255, 0.22)'};
            """
        )
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(10, 0, 10, 0)

        lbl_title = QLabel(title)
        lbl_title.setStyleSheet(
            f"color: {'#EF4444' if danger else '#00F0FF'}; font-family: 'Consolas', monospace; "
            "font-size: 10px; font-weight: bold; letter-spacing: 1px; border: none; background: transparent;"
        )
        lbl_code = QLabel(code)
        lbl_code.setStyleSheet(
            "color: #4B6A7D; font-family: 'Consolas', monospace; font-size: 10px; border: none; background: transparent;"
        )
        h_layout.addWidget(lbl_title)
        h_layout.addStretch()
        h_layout.addWidget(lbl_code)
        self.root_layout.addWidget(header)

        self.body = QWidget()
        self.body.setStyleSheet("background: transparent; border: none;")
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(10, 8, 10, 8)
        self.body_layout.setSpacing(6)
        self.root_layout.addWidget(self.body, 1)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)
        c = QColor("#EF4444") if self.danger else QColor("#00F0FF")
        painter.setPen(QPen(c, 2))
        w, h = self.width(), self.height()
        L = 10
        # Top-left & bottom-right eDEX corner accents
        painter.drawLine(0, 0, L, 0)
        painter.drawLine(0, 0, 0, L)
        painter.drawLine(w - L - 1, h - 1, w - 1, h - 1)
        painter.drawLine(w - 1, h - L - 1, w - 1, h - 1)


class CpuSparklineWidget(QWidget):
    """Live scrolling dual-channel CPU (cyan area) + RAM (violet) telemetry graph."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(54)
        self.cpu_samples = deque([0.0] * 45, maxlen=45)
        self.ram_samples = deque([0.0] * 45, maxlen=45)

    def push_value(self, cpu_pct: float, ram_pct: float = 0.0):
        self.cpu_samples.append(max(0.0, min(100.0, float(cpu_pct))))
        self.ram_samples.append(max(0.0, min(100.0, float(ram_pct))))
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        painter.fillRect(0, 0, w, h, QColor(3, 7, 13))
        painter.setPen(QPen(QColor(0, 240, 255, 32), 1))
        painter.drawRect(0, 0, w - 1, h - 1)
        for frac in (0.25, 0.5, 0.75):
            painter.drawLine(0, int(h * frac), w, int(h * frac))

        if len(self.cpu_samples) < 2:
            return

        step_x = w / (len(self.cpu_samples) - 1)

        # RAM line (violet)
        ram_pts = [QPointF(i * step_x, h - 3 - ((v / 100.0) * (h - 6))) for i, v in enumerate(self.ram_samples)]
        painter.setPen(QPen(QColor(168, 85, 247, 175), 1.3))
        for i in range(len(ram_pts) - 1):
            painter.drawLine(ram_pts[i], ram_pts[i + 1])

        # CPU area fill + crisp cyan line
        from PySide6.QtGui import QPainterPath
        cpu_pts = [QPointF(i * step_x, h - 3 - ((v / 100.0) * (h - 6))) for i, v in enumerate(self.cpu_samples)]
        area = QPainterPath()
        area.moveTo(0, h - 1)
        for pt in cpu_pts:
            area.lineTo(pt)
        area.lineTo(w, h - 1)
        area.closeSubpath()

        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor(0, 240, 255, 75))
        grad.setColorAt(1.0, QColor(0, 240, 255, 6))
        painter.fillPath(area, QBrush(grad))

        painter.setPen(QPen(QColor("#00F0FF"), 1.7))
        for i in range(len(cpu_pts) - 1):
            painter.drawLine(cpu_pts[i], cpu_pts[i + 1])

        # Legend
        painter.setFont(QFont("Consolas", 8))
        painter.setPen(QColor("#00F0FF"))
        painter.drawText(6, 12, f"CPU {int(self.cpu_samples[-1])}%")
        painter.setPen(QColor("#A855F7"))
        painter.drawText(58, 12, f"RAM {int(self.ram_samples[-1])}%")


class HolographicCoreWidget(QWidget):
    """Real 3D-projected Rotating AI Neural Lattice Sphere + Audio-Wave Ring + JARVIS HUD."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(200)
        self.state_name = "IDLE"
        self.angle = 0.0
        self.speed = 1.0
        self.color = QColor("#00F0FF")
        self.secondary = QColor("#A855F7")

        # Precompute 18 Fibonacci sphere points for smooth 3D neural mesh
        self._sphere_pts = []
        n_pts = 18
        golden = math.pi * (3.0 - math.sqrt(5.0))
        for i in range(n_pts):
            y = 1.0 - (i / float(n_pts - 1)) * 2.0
            radius_at_y = math.sqrt(max(0.0, 1.0 - y * y))
            theta = golden * i
            self._sphere_pts.append((math.cos(theta) * radius_at_y, y, math.sin(theta) * radius_at_y))

        # Precompute trig tables for tick dial (36 ticks) and pulse ring (24 bars)
        self._tick_trig = [
            (math.cos(math.radians(d)), math.sin(math.radians(d)), d % 30 == 0)
            for d in range(0, 360, 10)
        ]
        self._bar_angles = [(i / 24.0) * math.pi * 2.0 for i in range(24)]

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(40)

    def set_state(self, state_name: str):
        self.state_name = state_name.upper()
        hex_c = STATE_COLORS.get(self.state_name, "#00F0FF")
        self.color = QColor(hex_c)
        if self.state_name in ("THINKING", "EXECUTING"):
            self.speed = 2.1
        elif self.state_name in ("LISTENING", "SPEAKING"):
            self.speed = 1.5
        else:
            self.speed = 1.0
        self.update()

    def _tick(self):
        self.angle += 0.024 * self.speed
        self.update()

    def paintEvent(self, event):
        from PySide6.QtGui import QRadialGradient
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, (h / 2.0) - 8.0
        r = min(w, h) * 0.34

        c_r, c_g, c_b = self.color.red(), self.color.green(), self.color.blue()
        pulse = 0.90 + 0.10 * math.sin(self.angle * 3.2)

        # 1. Volumetric AI Plasma Core Glow
        glow = QRadialGradient(cx, cy, r * 1.45 * pulse)
        glow.setColorAt(0.0, QColor(c_r, c_g, c_b, 85))
        glow.setColorAt(0.35, QColor(c_r, c_g, c_b, 35))
        glow.setColorAt(0.75, QColor(self.secondary.red(), self.secondary.green(), self.secondary.blue(), 14))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.fillRect(0, 0, w, h, QBrush(glow))

        # 2. Outer Precision 360-degree HUD Tick Dial (precomputed trig)
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(math.degrees(-self.angle * 0.22))
        pen_major = QPen(QColor(c_r, c_g, c_b, 160), 1.3)
        pen_minor = QPen(QColor(c_r, c_g, c_b, 55), 0.9)
        for cos_a, sin_a, is_major in self._tick_trig:
            inner = r * (1.24 if is_major else 1.29)
            outer = r * 1.34
            painter.setPen(pen_major if is_major else pen_minor)
            painter.drawLine(QPointF(cos_a * inner, sin_a * inner), QPointF(cos_a * outer, sin_a * outer))
        painter.restore()

        # 3. JARVIS Segmented Rotating Arc Brackets
        arc_specs = [
            (r * 1.15, 1.8, self.angle * 28.0, 75, 165, self.color),
            (r * 1.02, 1.4, -self.angle * 42.0, 50, 130, self.secondary),
            (r * 0.88, 1.2, self.angle * 55.0, 90, 120, self.color),
        ]
        for rad_arc, pen_w, rot_offset, span1, alpha, col in arc_specs:
            rect_f = (cx - rad_arc, cy - rad_arc, rad_arc * 2, rad_arc * 2)
            painter.setPen(QPen(QColor(col.red(), col.green(), col.blue(), alpha), pen_w))
            start_deg = int(rot_offset % 360)
            painter.drawArc(int(rect_f[0]), int(rect_f[1]), int(rect_f[2]), int(rect_f[3]), start_deg * 16, span1 * 16)
            painter.drawArc(int(rect_f[0]), int(rect_f[1]), int(rect_f[2]), int(rect_f[3]), (start_deg + 180) * 16, span1 * 16)

        # 4. 24-Bar Radial AI Voice / Neural Pulse Ring
        wave_amp = 0.16 if self.state_name in ("LISTENING", "SPEAKING", "THINKING", "EXECUTING") else 0.06
        bar_base = r * 0.72
        painter.setPen(QPen(QColor(c_r, c_g, c_b, 185), 2.0))
        for i, base_ang in enumerate(self._bar_angles):
            ang = base_ang + self.angle * 0.4
            wave = 0.5 + 0.5 * math.sin(self.angle * 5.5 + i * 0.9)
            bar_len = r * (0.04 + wave_amp * wave)
            cos_a, sin_a = math.cos(ang), math.sin(ang)
            painter.drawLine(
                QPointF(cx + cos_a * bar_base, cy + sin_a * bar_base),
                QPointF(cx + cos_a * (bar_base + bar_len), cy + sin_a * (bar_base + bar_len)),
            )

        # 5. Real 3D Projected Rotating Neural Lattice Sphere
        ax = self.angle * 0.65
        ay = self.angle * 0.95
        cos_ax, sin_ax = math.cos(ax), math.sin(ax)
        cos_ay, sin_ay = math.cos(ay), math.sin(ay)
        sphere_r = r * 0.56 * pulse

        projected = []
        for px, py, pz in self._sphere_pts:
            x1 = px * cos_ay - pz * sin_ay
            z1 = px * sin_ay + pz * cos_ay
            y2 = py * cos_ax - z1 * sin_ax
            z2 = py * sin_ax + z1 * cos_ax
            depth = (z2 + 1.4) / 2.4
            projected.append((cx + x1 * sphere_r, cy + y2 * sphere_r, z2, depth))

        # Synapse connections (single shared pen to avoid per-line QPen allocation)
        painter.setPen(QPen(QColor(c_r, c_g, c_b, 115), 1.0))
        max_dist_sq = (sphere_r * 1.05) ** 2
        for i in range(len(projected)):
            x1, y1, _z1, _d1 = projected[i]
            for j in range(i + 1, len(projected)):
                x2, y2, _z2, _d2 = projected[j]
                if (x1 - x2) ** 2 + (y1 - y2) ** 2 < max_dist_sq:
                    painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # Glowing 3D nodes (back-to-front)
        for sx, sy, _z, depth in sorted(projected, key=lambda p: p[2]):
            nr = 1.6 + depth * 2.2
            alpha = int(max(60, min(255, depth * 255)))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(c_r, c_g, c_b, alpha)))
            painter.drawEllipse(QPointF(sx, sy), nr, nr)
            if depth > 0.72:
                painter.setBrush(QBrush(QColor(255, 255, 255, int(alpha * 0.85))))
                painter.drawEllipse(QPointF(sx, sy), nr * 0.48, nr * 0.48)

        # 6. Corner HUD Reticles
        painter.setPen(QPen(QColor(c_r, c_g, c_b, 120), 1.4))
        pad, L = 12, 14
        painter.drawLine(pad, pad, pad + L, pad)
        painter.drawLine(pad, pad, pad, pad + L)
        painter.drawLine(w - pad - L, pad, w - pad, pad)
        painter.drawLine(w - pad, pad, w - pad, pad + L)
        painter.drawLine(pad, h - pad, pad + L, h - pad)
        painter.drawLine(pad, h - pad - L, pad, h - pad)
        painter.drawLine(w - pad - L, h - pad, w - pad, h - pad)
        painter.drawLine(w - pad, h - pad - L, w - pad, h - pad)

        # 7. Sleek Bottom State Pill (Leaves 3D AI Core 100% Unobstructed)
        badge_w, badge_h = 152, 22
        bx, by = cx - badge_w / 2.0, h - 30.0
        painter.setBrush(QBrush(QColor(4, 7, 13, 225)))
        painter.setPen(QPen(QColor(c_r, c_g, c_b, 165), 1.1))
        painter.drawRoundedRect(int(bx), int(by), badge_w, badge_h, 11, 11)

        painter.setPen(self.color)
        font = QFont("Consolas", 9, QFont.Bold)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 1.8)
        painter.setFont(font)
        painter.drawText(int(bx), int(by), badge_w, badge_h, Qt.AlignCenter, f"● {self.state_name}")


# ==============================================================================
# BACKEND BRIDGE (PRESERVED FOR FULL COMPATIBILITY)
# ==============================================================================

class DashboardBridge(QObject):
    stats_updated = Signal(int, float, int, int)
    network_battery_updated = Signal(float, float, int)
    state_changed = Signal(str)
    persona_changed = Signal(str)
    chat_message_received = Signal(str, str)
    terminal_log_received = Signal(str)
    mobile_pairing_url_received = Signal(str)
    mobile_connection_info_received = Signal(str, str)

    security_alert = Signal(str, str, str)
    mission_updated = Signal(str, str, str, int, str)
    awareness_updated = Signal(str, str, str, str)
    memory_graph_data = Signal(str)
    timeline_event_added = Signal(str, str, str)
    agent_list_updated = Signal(str)
    brain_panel_updated = Signal(str, str, str, str)

    def __init__(self, pipeline_manager=None, parent=None, main_window=None):
        super().__init__(parent)
        self.pipeline_manager = pipeline_manager
        self.main_window = main_window

        from core.tool_manager.permission_system import permission_system
        permission_system.set_bridge_callback(self._on_security_alert)

    def _on_security_alert(self, req_id, command, risk_level):
        self.security_alert.emit(req_id, command, risk_level)
        self.terminal_log_received.emit(f"[GUARDIAN] Security Alert! Sandbox paused: {command}")

    @Slot(str, bool)
    def resolve_security_alert(self, req_id, approved):
        from core.tool_manager.permission_system import permission_system
        if approved:
            self.terminal_log_received.emit("[GUARDIAN] User APPROVED execution.")
        else:
            self.terminal_log_received.emit("[GUARDIAN] User DENIED execution.")
        permission_system.resolve_approval(req_id, approved)

    @Slot(str)
    def receive_text_command(self, text):
        pm = self.pipeline_manager
        if not pm and self.main_window and getattr(self.main_window, 'pipeline_manager', None):
            pm = self.main_window.pipeline_manager
            self.pipeline_manager = pm
        if pm:
            pm.process_text_command(text)
        else:
            self.terminal_log_received.emit("[SYSTEM] AI Pipeline is still starting up. Please try again in a moment.")

    @Slot(str)
    def execute_quick_action(self, action):
        pm = self.pipeline_manager or (getattr(self.main_window, 'pipeline_manager', None) if self.main_window else None)
        if action == "LISTEN":
            if pm:
                pm.on_wake_word_detected()
                self.terminal_log_received.emit("[VOICE] Listening activated...")
            else:
                self.terminal_log_received.emit("[SYSTEM] Voice pipeline is still initializing.")
        elif action == "MUTE":
            if pm and hasattr(pm, 'wakeword'):
                pm.wakeword.stop()
                self.terminal_log_received.emit("[SYSTEM] Microphone muted.")
        elif action == "LOCK":
            ctypes.windll.user32.LockWorkStation()
            self.terminal_log_received.emit("[SECURITY] Workstation locked.")
        elif action == "CLEAR":
            from core.utils.memory_manager import MemoryManager
            MemoryManager.aggressive_cleanup()
            self.terminal_log_received.emit("[SYSTEM] Memory cache cleared.")
        elif action == "STOP":
            from core.pipeline.state_manager import AssistantState
            if pm:
                pm.state_manager.transition_to(AssistantState.IDLE)
                self.terminal_log_received.emit("[SYSTEM] Operation halted manually.")
        elif action == "ORB":
            if self.main_window:
                self.main_window.toggle_interface(target="TOGGLE_DEFAULT")
                self.terminal_log_received.emit("[SYSTEM] Switching interface...")

    @Slot(str)
    def spawn_agent(self, task):
        self.terminal_log_received.emit(f"[AGENT] Spawning background agent: '{task}'")
        if hasattr(self.pipeline_manager, 'spawn_background_agent'):
            self.pipeline_manager.spawn_background_agent(task)
        else:
            self.terminal_log_received.emit("[INFO] Background agent manager ready.")

    @Slot()
    def request_mobile_pairing_url(self):
        from mobile.server import ACTIVE_PORT, AUTH_PIN
        local_ip = self._get_local_ip()
        port = ACTIVE_PORT if ACTIVE_PORT else 8083
        url = f"http://{local_ip}:{port}/?pin={AUTH_PIN}"
        self.terminal_log_received.emit(f"[NETWORK] Pairing URL: {url}")
        self.mobile_pairing_url_received.emit(url)

    @Slot()
    def request_mobile_connection_info(self):
        from mobile.server import ACTIVE_PORT, AUTH_PIN
        local_ip = self._get_local_ip()
        port = ACTIVE_PORT if ACTIVE_PORT else 8083
        self.mobile_connection_info_received.emit(f"{local_ip}:{port}", str(AUTH_PIN))

    @staticmethod
    def _get_local_ip() -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"


# ==============================================================================
# PURE PYTHON eDEX-UI AUTONOMOUS COMMAND CENTER
# ==============================================================================

class DashboardWindow(QMainWindow):
    internal_chat_signal = Signal(str, str)
    internal_state_signal = Signal(str)
    internal_persona_signal = Signal(str)
    _telemetry_ready = Signal(dict)
    _logs_ready = Signal(list)

    def __init__(self, pipeline_manager=None, main_window=None):
        super().__init__()
        self.setWindowTitle("UGI AI - Autonomous Command Center")
        self.setWindowFlags(Qt.Window)
        self.pipeline_manager = pipeline_manager
        self.main_window = main_window

        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_ico = os.path.join(self.base_dir, "assets", "ugi_cloud_3d.ico")
        icon_png = os.path.join(self.base_dir, "assets", "ugi_logo.png")
        icon_path = icon_ico if os.path.exists(icon_ico) else icon_png
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.resize(1366, 768)
        self.setMinimumSize(1024, 620)

        from PySide6.QtGui import QGuiApplication
        screen = QGuiApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(max(0, (geo.width() - 1366) // 2), max(0, (geo.height() - 768) // 2))

        self._minimized_to_island = False
        self._is_closing = False
        self.dynamic_island = DynamicIslandWidget()
        self.dynamic_island.restore_requested.connect(self._restore_from_island)

        self.bridge = DashboardBridge(pipeline_manager=pipeline_manager, parent=self, main_window=main_window)
        self.internal_chat_signal.connect(self._safe_send_chat, Qt.QueuedConnection)
        self.internal_state_signal.connect(self._safe_set_state, Qt.QueuedConnection)
        self.internal_persona_signal.connect(self._safe_set_persona, Qt.QueuedConnection)

        if self.pipeline_manager and hasattr(self.pipeline_manager, 'state_manager'):
            self.pipeline_manager.state_manager.register_persona_callback(self.on_persona_changed)

        self._current_sandbox_req_id = None
        self._last_log_pos = 0
        self._telemetry_busy = False
        self._logs_busy = False
        self._telemetry_tick = 0
        self._cached_top_procs = []
        self._last_agent_snapshot = None
        self.last_net_io = psutil.net_io_counters()

        self._build_ui(icon_png)
        self._connect_bridge_signals()
        self._telemetry_ready.connect(self._apply_telemetry, Qt.QueuedConnection)
        self._logs_ready.connect(self._apply_logs, Qt.QueuedConnection)

        # Timers (Real Live Data)
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start(1000)

        self.stats_timer = QTimer(self)
        self.stats_timer.timeout.connect(self.update_telemetry)

        self.log_timer = QTimer(self)
        self.log_timer.timeout.connect(self._poll_real_logs)

        self.auto_hide_timer = QTimer(self)
        self.auto_hide_timer.setSingleShot(True)
        self.auto_hide_timer.timeout.connect(self.hide)

        self._update_clock()
        self._add_timeline_event("SYSTEM", "Native Python eDEX-UI Command Center online.")

    # ------------------------------------------------------------------
    # BUILD PURE PYTHON eDEX-UI LAYOUT
    # ------------------------------------------------------------------
    def _build_ui(self, icon_png: str):
        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #04070D;
            }
            QLabel {
                color: #E2F1F8;
                font-family: 'Consolas', monospace;
            }
            QProgressBar {
                background-color: rgba(255, 255, 255, 0.06);
                border: 1px solid rgba(0, 240, 255, 0.18);
                height: 6px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #00F0FF;
            }
            QPushButton {
                background-color: rgba(11, 21, 34, 220);
                border: 1px solid rgba(0, 240, 255, 0.32);
                color: #00F0FF;
                font-family: 'Consolas', monospace;
                font-size: 10.5px;
                font-weight: bold;
                padding: 6px 10px;
            }
            QPushButton:hover {
                background-color: rgba(0, 240, 255, 0.18);
                border-color: #00F0FF;
            }
            QListWidget {
                background-color: transparent;
                border: none;
                color: #E2F1F8;
                font-family: 'Consolas', monospace;
                font-size: 10.5px;
                outline: none;
            }
            QListWidget::item {
                padding: 4px 6px;
                margin-bottom: 3px;
                background-color: rgba(11, 21, 34, 190);
                border-left: 2px solid rgba(0, 240, 255, 0.35);
            }
            """
        )

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(10)

        # ================= TOP BAR =================
        topbar = QFrame()
        topbar.setFixedHeight(40)
        topbar.setStyleSheet(
            "background-color: rgba(7, 13, 22, 240); "
            "border: 1px solid rgba(0, 240, 255, 0.28); "
            "border-top: 2px solid #00F0FF;"
        )
        tb = QHBoxLayout(topbar)
        tb.setContentsMargins(12, 0, 12, 0)
        tb.setSpacing(10)

        logo_lbl = QLabel()
        logo_lbl.setFixedSize(24, 24)
        logo_lbl.setStyleSheet("border: none; background: transparent;")
        if os.path.exists(icon_png):
            logo_lbl.setPixmap(QPixmap(icon_png).scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        tb.addWidget(logo_lbl)

        sys_lbl = QLabel("UGI_OS // NATIVE PYTHON")
        sys_lbl.setStyleSheet("color: #00F0FF; font-weight: bold; font-size: 11px; border: none;")
        tb.addWidget(sys_lbl)

        self.lbl_persona = QLabel("MODE: NORMAL")
        self.lbl_persona.setStyleSheet("color: #7DA2B8; font-size: 10.5px; border: none;")
        tb.addWidget(self.lbl_persona)

        tb.addStretch()
        title_lbl = QLabel("AUTONOMOUS COMMAND CENTER")
        title_lbl.setStyleSheet(
            "color: #E2F1F8; font-size: 14px; font-weight: bold; letter-spacing: 3px; border: none;"
        )
        tb.addWidget(title_lbl)
        tb.addStretch()

        self.lbl_clock = QLabel("00:00:00")
        self.lbl_clock.setStyleSheet(
            "color: #00F0FF; font-weight: bold; font-size: 12px; padding: 3px 8px; "
            "background: rgba(0, 240, 255, 0.08); border: 1px solid rgba(0, 240, 255, 0.3);"
        )
        tb.addWidget(self.lbl_clock)

        self.lbl_guardian_pill = QLabel("GUARDIAN: ACTIVE")
        self.lbl_guardian_pill.setStyleSheet(
            "color: #10B981; font-weight: bold; font-size: 10.5px; padding: 3px 8px; "
            "background: rgba(16, 185, 129, 0.08); border: 1px solid rgba(16, 185, 129, 0.4);"
        )
        tb.addWidget(self.lbl_guardian_pill)

        self.lbl_ip_pill = QLabel(f"IP: {DashboardBridge._get_local_ip()}")
        self.lbl_ip_pill.setStyleSheet(
            "color: #7DA2B8; font-weight: bold; font-size: 10.5px; padding: 3px 8px; "
            "background: rgba(11, 21, 34, 200); border: 1px solid rgba(0, 240, 255, 0.25);"
        )
        tb.addWidget(self.lbl_ip_pill)

        root.addWidget(topbar)

        # ================= 3-COLUMN WORKSPACE =================
        workspace = QHBoxLayout()
        workspace.setSpacing(10)
        root.addLayout(workspace, 1)

        # ---------- LEFT COLUMN (290px) ----------
        left_col = QVBoxLayout()
        left_col.setSpacing(10)
        left_wrap = QWidget()
        left_wrap.setFixedWidth(295)
        left_wrap.setLayout(left_col)
        workspace.addWidget(left_wrap)

        # SYS.01 Telemetry
        p_telem = EdexPanel("SYSTEM TELEMETRY", "SYS.01")
        self.cpu_spark = CpuSparklineWidget()
        p_telem.body_layout.addWidget(self.cpu_spark)

        self.lbl_cpu, self.bar_cpu = self._make_telem_row(p_telem.body_layout, "CPU LOAD", "#00F0FF")
        self.lbl_ram, self.bar_ram = self._make_telem_row(p_telem.body_layout, "MEMORY (RAM)", "#A855F7")
        self.lbl_disk, self.bar_disk = self._make_telem_row(p_telem.body_layout, "DISK (C:)", "#10B981")
        self.lbl_batt, self.bar_batt = self._make_telem_row(p_telem.body_layout, "POWER / BATT", "#F59E0B")

        net_row = QHBoxLayout()
        net_row.setSpacing(6)
        self.lbl_net_dl = self._make_stat_box(net_row, "NET DL", "-- KB/s", "#00F0FF")
        self.lbl_net_ul = self._make_stat_box(net_row, "NET UL", "-- KB/s", "#A855F7")
        p_telem.body_layout.addLayout(net_row)

        sys_row = QHBoxLayout()
        sys_row.setSpacing(6)
        self.lbl_procs = self._make_stat_box(sys_row, "PROCESSES", "--", "#10B981")
        self.lbl_uptime = self._make_stat_box(sys_row, "UPTIME", "--", "#F59E0B")
        p_telem.body_layout.addLayout(sys_row)
        left_col.addWidget(p_telem)

        # SNS.02 Awareness
        p_aware = EdexPanel("UGI AWARENESS", "SNS.02")
        self.lbl_user = self._make_kv_row(p_aware.body_layout, "USER", f"{os.getenv('USERNAME', 'USER')} // AUTH", "#00F0FF")
        self.lbl_active_win = self._make_kv_row(p_aware.body_layout, "ACTIVE WIN", "DETECTING...", "#E2F1F8")
        self.lbl_mic = self._make_kv_row(p_aware.body_layout, "MICROPHONE", "READY", "#00F0FF")
        self.lbl_net_state = self._make_kv_row(p_aware.body_layout, "NETWORK", "ONLINE", "#10B981")
        left_col.addWidget(p_aware)

        # SEC.03 Guardian
        p_guard = EdexPanel("UGI GUARDIAN", "SEC.03", danger=True)
        self.lbl_admin_mode = self._make_kv_row(p_guard.body_layout, "ADMIN MODE", "CHECKING...", "#F59E0B")
        self.lbl_threat = self._make_kv_row(p_guard.body_layout, "THREAT LEVEL", "LOW", "#00F0FF")

        self.sandbox_box = QFrame()
        self.sandbox_box.setVisible(False)
        self.sandbox_box.setStyleSheet(
            "background-color: rgba(239, 68, 68, 0.14); border: 1px solid rgba(239, 68, 68, 0.55); padding: 6px;"
        )
        sb_layout = QVBoxLayout(self.sandbox_box)
        sb_layout.setContentsMargins(6, 6, 6, 6)
        sb_layout.setSpacing(4)
        self.lbl_sandbox_cmd = QLabel("Approval required")
        self.lbl_sandbox_cmd.setWordWrap(True)
        self.lbl_sandbox_cmd.setStyleSheet("color: #FCA5A5; font-size: 10px; border: none;")
        sb_layout.addWidget(self.lbl_sandbox_cmd)

        sb_btns = QHBoxLayout()
        btn_allow = QPushButton("ALLOW")
        btn_allow.setStyleSheet("color: #10B981; border-color: #10B981;")
        btn_allow.clicked.connect(lambda: self._resolve_sandbox(True))
        btn_deny = QPushButton("DENY")
        btn_deny.setStyleSheet("color: #EF4444; border-color: #EF4444;")
        btn_deny.clicked.connect(lambda: self._resolve_sandbox(False))
        sb_btns.addWidget(btn_allow)
        sb_btns.addWidget(btn_deny)
        sb_layout.addLayout(sb_btns)
        p_guard.body_layout.addWidget(self.sandbox_box)

        btn_lock = QPushButton("EMERGENCY LOCKDOWN")
        btn_lock.setStyleSheet(
            "color: #EF4444; border-color: rgba(239, 68, 68, 0.6); background: rgba(239, 68, 68, 0.12);"
        )
        btn_lock.clicked.connect(lambda: self.bridge.execute_quick_action("LOCK"))
        p_guard.body_layout.addWidget(btn_lock)
        left_col.addWidget(p_guard)

        # ---------- CENTER COLUMN (FLEX) ----------
        center_col = QVBoxLayout()
        center_col.setSpacing(10)
        workspace.addLayout(center_col, 1)

        # CORE.00 Holographic Core
        p_core = EdexPanel("HOLOGRAPHIC NEURAL CORE", "CORE.00")
        self.core_widget = HolographicCoreWidget()
        p_core.body_layout.addWidget(self.core_widget, 1)
        center_col.addWidget(p_core, 12)

        # NRL.04 Neural Pipeline & Brain
        p_neural = EdexPanel("AI NEURAL PIPELINE & BRAIN", "NRL.04")
        pipe_row = QHBoxLayout()
        pipe_row.setSpacing(4)
        self.pipe_nodes = {}
        for idx, name in enumerate(["VOICE", "STT", "INTENT", "AI BRAIN", "TOOLS", "AUTO", "WIN_OS"]):
            lbl = QLabel(name)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(
                "padding: 4px 7px; border: 1px solid rgba(0, 240, 255, 0.25); "
                "background: rgba(11, 21, 34, 210); color: #7DA2B8; font-size: 9.5px; font-weight: bold;"
            )
            self.pipe_nodes[name] = lbl
            pipe_row.addWidget(lbl, 1)
            if idx < 6:
                arrow = QLabel("─")
                arrow.setAlignment(Qt.AlignCenter)
                arrow.setStyleSheet("color: rgba(0, 240, 255, 0.4); border: none;")
                pipe_row.addWidget(arrow)
        p_neural.body_layout.addLayout(pipe_row)

        brain_row = QHBoxLayout()
        brain_row.setSpacing(6)
        self.lbl_intent = self._make_stat_box(brain_row, "INTENT", "WAITING", "#00F0FF")
        self.lbl_goal = self._make_stat_box(brain_row, "GOAL", "STANDBY", "#E2F1F8")
        self.lbl_action = self._make_stat_box(brain_row, "ACTION", "NONE", "#A855F7")
        self.lbl_conf = self._make_stat_box(brain_row, "CONF", "--", "#10B981")
        p_neural.body_layout.addLayout(brain_row)
        center_col.addWidget(p_neural, 0)

        # TTY.05 Live Terminal & Command Input
        p_term = EdexPanel("MAIN SHELL // LIVE LOGS & COMMAND", "TTY.05")
        self.terminal_view = QPlainTextEdit()
        self.terminal_view.setReadOnly(True)
        self.terminal_view.setMaximumBlockCount(200)
        self.terminal_view.setStyleSheet(
            "background-color: #020408; border: 1px solid rgba(0, 240, 255, 0.22); "
            "color: #8BE9FD; font-family: 'Consolas', monospace; font-size: 10.5px; padding: 6px;"
        )
        self.terminal_view.appendPlainText("[SYSTEM] Native Python eDEX Command Center Initialized.")
        p_term.body_layout.addWidget(self.terminal_view, 1)

        cmd_row = QHBoxLayout()
        cmd_row.setSpacing(6)
        self.cmd_input = QLineEdit()
        self.cmd_input.setPlaceholderText("UGI> Type a command or message and press Enter...")
        self.cmd_input.setStyleSheet(
            "background-color: #020408; border: 1px solid rgba(0, 240, 255, 0.35); "
            "color: #E2F1F8; font-family: 'Consolas', monospace; font-size: 11px; padding: 5px 8px;"
        )
        self.cmd_input.returnPressed.connect(self._on_submit_command)
        cmd_row.addWidget(self.cmd_input, 1)

        for label, act in [("LISTEN", "LISTEN"), ("MUTE", "MUTE"), ("CLEAR", "CLEAR"), ("STOP", "STOP"), ("AVATAR", "ORB")]:
            b = QPushButton(label)
            b.clicked.connect(lambda _=False, a=act: self.bridge.execute_quick_action(a))
            cmd_row.addWidget(b)
        p_term.body_layout.addLayout(cmd_row)
        center_col.addWidget(p_term, 9)

        # ---------- RIGHT COLUMN (310px) ----------
        right_col = QVBoxLayout()
        right_col.setSpacing(10)
        right_wrap = QWidget()
        right_wrap.setFixedWidth(310)
        right_wrap.setLayout(right_col)
        workspace.addWidget(right_wrap)

        # MSN.06 Active Processes (Real psutil)
        p_procs = EdexPanel("TOP SYSTEM PROCESSES", "MSN.06")
        self.proc_list = QListWidget()
        p_procs.body_layout.addWidget(self.proc_list, 1)
        right_col.addWidget(p_procs, 1)

        # AGT.07 Services & Agents (Real port checks)
        p_agents = EdexPanel("SERVICES & AGENTS", "AGT.07")
        self.svc_admin = self._make_kv_row(p_agents.body_layout, "ADMIN API (:5000)", "CHECKING...", "#7DA2B8")
        self.svc_mobile = self._make_kv_row(p_agents.body_layout, "MOBILE API (:8083)", "CHECKING...", "#7DA2B8")
        self.svc_dh = self._make_kv_row(p_agents.body_layout, "AVATAR (:8085)", "CHECKING...", "#7DA2B8")
        self.agent_list_widget = QListWidget()
        self.agent_list_widget.addItem("PLANNER AGENT       [READY]")
        self.agent_list_widget.addItem("EXECUTOR AGENT      [READY]")
        self.agent_list_widget.addItem("RESEARCH AGENT      [READY]")
        p_agents.body_layout.addWidget(self.agent_list_widget, 1)
        right_col.addWidget(p_agents, 1)

        # LOG.08 Activity Timeline
        p_time = EdexPanel("ACTIVITY TIMELINE", "LOG.08")
        self.timeline_list = QListWidget()
        p_time.body_layout.addWidget(self.timeline_list, 1)
        right_col.addWidget(p_time, 1)

    # ------------------------------------------------------------------
    # UI HELPER BUILDERS
    # ------------------------------------------------------------------
    def _make_telem_row(self, parent_layout, title: str, color: str):
        wrap = QVBoxLayout()
        wrap.setSpacing(2)
        top = QHBoxLayout()
        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("color: #7DA2B8; font-size: 10px;")
        lbl_v = QLabel("--")
        lbl_v.setStyleSheet(f"color: {color}; font-size: 10.5px; font-weight: bold;")
        top.addWidget(lbl_t)
        top.addStretch()
        top.addWidget(lbl_v)
        wrap.addLayout(top)

        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(0)
        bar.setTextVisible(False)
        bar.setFixedHeight(6)
        bar.setStyleSheet(
            f"QProgressBar {{ background-color: rgba(255,255,255,0.06); border: 1px solid rgba(0,240,255,0.16); }} "
            f"QProgressBar::chunk {{ background-color: {color}; }}"
        )
        wrap.addWidget(bar)
        parent_layout.addLayout(wrap)
        return lbl_v, bar

    def _make_stat_box(self, parent_layout, title: str, default_val: str, color: str):
        box = QFrame()
        box.setStyleSheet(
            "background-color: rgba(11, 21, 34, 210); border: 1px solid rgba(0, 240, 255, 0.22); padding: 4px 6px;"
        )
        v = QVBoxLayout(box)
        v.setContentsMargins(4, 3, 4, 3)
        v.setSpacing(1)
        lt = QLabel(title)
        lt.setStyleSheet("color: #4B6A7D; font-size: 9px; border: none;")
        lv = QLabel(default_val)
        lv.setStyleSheet(f"color: {color}; font-size: 10.5px; font-weight: bold; border: none;")
        v.addWidget(lt)
        v.addWidget(lv)
        parent_layout.addWidget(box, 1)
        return lv

    def _make_kv_row(self, parent_layout, key: str, val: str, color: str):
        row = QFrame()
        row.setStyleSheet(
            "background-color: rgba(11, 21, 34, 200); border-left: 2px solid rgba(0, 240, 255, 0.35);"
        )
        h = QHBoxLayout(row)
        h.setContentsMargins(7, 4, 7, 4)
        lk = QLabel(key)
        lk.setStyleSheet("color: #7DA2B8; font-size: 10px; border: none;")
        lv = QLabel(val)
        lv.setStyleSheet(f"color: {color}; font-size: 10px; font-weight: bold; border: none;")
        h.addWidget(lk)
        h.addStretch()
        h.addWidget(lv)
        parent_layout.addWidget(row)
        return lv

    # ------------------------------------------------------------------
    # BRIDGE SIGNALS & REAL DATA POLLING
    # ------------------------------------------------------------------
    def _connect_bridge_signals(self):
        self.bridge.terminal_log_received.connect(self._append_terminal_log)
        self.bridge.security_alert.connect(self._show_sandbox_alert)
        self.bridge.brain_panel_updated.connect(self._update_brain_panel)
        self.bridge.timeline_event_added.connect(lambda _ts, t, d: self._add_timeline_event(t, d))

    def _update_clock(self):
        self.lbl_clock.setText(datetime.now().strftime("%H:%M:%S"))

    def _on_submit_command(self):
        txt = self.cmd_input.text().strip()
        if not txt:
            return
        self.cmd_input.clear()
        self._append_terminal_log(f"UGI> {txt}")
        self._add_timeline_event("USER", txt)
        self.bridge.receive_text_command(txt)

    def _append_terminal_log(self, text: str):
        self.terminal_view.appendPlainText(text)
        sb = self.terminal_view.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _add_timeline_event(self, ev_type: str, desc: str):
        ts = datetime.now().strftime("%H:%M:%S")
        item = QListWidgetItem(f"{ts} [{ev_type}] {desc}")
        self.timeline_list.insertItem(0, item)
        while self.timeline_list.count() > 30:
            self.timeline_list.takeItem(self.timeline_list.count() - 1)

    def _show_sandbox_alert(self, req_id: str, command: str, risk_level: str):
        self._current_sandbox_req_id = req_id
        self.lbl_sandbox_cmd.setText(f"[{risk_level}] {command}")
        self.sandbox_box.setVisible(True)
        self.lbl_guardian_pill.setText("GUARDIAN: APPROVAL")
        self.lbl_guardian_pill.setStyleSheet(
            "color: #EF4444; font-weight: bold; font-size: 10.5px; padding: 3px 8px; "
            "background: rgba(239, 68, 68, 0.14); border: 1px solid #EF4444;"
        )
        self._add_timeline_event("SECURITY", f"Approval needed: {command}")

    def _resolve_sandbox(self, approved: bool):
        if not self._current_sandbox_req_id:
            return
        req_id = self._current_sandbox_req_id
        self._current_sandbox_req_id = None
        self.sandbox_box.setVisible(False)
        self.lbl_guardian_pill.setText("GUARDIAN: ACTIVE")
        self.lbl_guardian_pill.setStyleSheet(
            "color: #10B981; font-weight: bold; font-size: 10.5px; padding: 3px 8px; "
            "background: rgba(16, 185, 129, 0.08); border: 1px solid rgba(16, 185, 129, 0.4);"
        )
        self.bridge.resolve_security_alert(req_id, approved)
        self._add_timeline_event("SECURITY", "Approved" if approved else "Denied")

    def _update_brain_panel(self, intent: str, goal: str, action: str, conf: str):
        self.lbl_intent.setText(intent or "WAITING")
        self.lbl_goal.setText((goal or "--")[:16])
        self.lbl_action.setText((action or "--")[:16])
        self.lbl_conf.setText(conf or "--")

    def _poll_real_logs(self):
        if self._logs_busy or getattr(self, '_is_closing', False):
            return
        self._logs_busy = True

        def _worker():
            lines = []
            try:
                log_path = os.path.join(self.base_dir, "logs", "app.log")
                if not os.path.exists(log_path):
                    log_path = os.path.join(self.base_dir, "logs", "ugi-startup.log")
                if os.path.exists(log_path):
                    size = os.path.getsize(log_path)
                    if size < self._last_log_pos:
                        self._last_log_pos = 0
                    if self._last_log_pos == 0 and size > 4096:
                        self._last_log_pos = size - 4096
                    with open(log_path, "r", encoding="utf-8", errors="replace") as f:
                        f.seek(self._last_log_pos)
                        new_data = f.read()
                        self._last_log_pos = f.tell()
                    lines = [ln.strip() for ln in new_data.splitlines() if ln.strip()]
            except Exception:
                pass
            finally:
                self._logs_busy = False
            if lines:
                self._logs_ready.emit(lines)

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_logs(self, lines: list):
        for line in lines[-20:]:
            self._append_terminal_log(line)

    @staticmethod
    def _get_active_window_title() -> str:
        try:
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value.strip()
                return (title[:22] + "...") if len(title) > 22 else title
        except Exception:
            pass
        return "DESKTOP"

    @staticmethod
    def _check_port(port: int) -> bool:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(0.08)
                return s.connect_ex(("127.0.0.1", port)) == 0
        except Exception:
            return False

    def update_telemetry(self):
        if self._telemetry_busy or getattr(self, '_is_closing', False):
            return
        self._telemetry_busy = True

        def _worker():
            data = {}
            try:
                cpu = int(psutil.cpu_percent(interval=None))
                mem = psutil.virtual_memory()
                used_gb = round((mem.total - mem.available) / (1024 ** 3), 1)
                total_gb = round(mem.total / (1024 ** 3), 1)
                disk = int(psutil.disk_usage("C:\\").percent)

                battery = psutil.sensors_battery()
                if battery:
                    batt_pct = int(battery.percent)
                    plug = "CHG" if battery.power_plugged else "BAT"
                    batt_str = f"{batt_pct}% ({plug})"
                else:
                    batt_pct = 100
                    batt_str = "100% (AC)"

                net_io = psutil.net_io_counters()
                dl_kbps = max(0.0, (net_io.bytes_recv - self.last_net_io.bytes_recv) / 1024.0 / 2.0)
                ul_kbps = max(0.0, (net_io.bytes_sent - self.last_net_io.bytes_sent) / 1024.0 / 2.0)
                self.last_net_io = net_io

                pids_count = len(psutil.pids())
                up_sec = int(time.time() - psutil.boot_time())
                hrs, rem = divmod(up_sec, 3600)
                mins = rem // 60

                self._telemetry_tick += 1
                if self._telemetry_tick % 3 == 1 or not self._cached_top_procs:
                    procs = []
                    for idx_p, p in enumerate(psutil.process_iter(["name", "memory_info"])):
                        if idx_p % 35 == 0:
                            time.sleep(0.001)  # Yield GIL so UI animation stays 100% smooth
                        try:
                            name = (p.info["name"] or "")[:18]
                            if name.lower() in ("system idle process", "idle"):
                                continue
                            mb = (p.info["memory_info"].rss / (1024 * 1024)) if p.info["memory_info"] else 0
                            procs.append((mb, name))
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            continue
                    procs.sort(reverse=True)
                    self._cached_top_procs = [f"{name:<18} {mb:6.0f} MB" for mb, name in procs[:7]]
                top_procs = self._cached_top_procs

                adm = None
                try:
                    from core.security.security_manager import security_manager
                    adm = "ON" if security_manager.admin_mode_enabled else "OFF"
                except Exception:
                    pass

                agent_rows = None
                try:
                    from core.tool_manager.manager import tool_manager
                    from core.plugins.plugin_manager import plugin_manager
                    t_count = len(tool_manager.list_tools())
                    p_count = len(plugin_manager.list_plugins())
                    agent_rows = (
                        f"REGISTERED TOOLS    [{t_count:02d} ACTIVE]",
                        f"LOADED PLUGINS      [{p_count:02d} ACTIVE]",
                        "PLANNER / EXECUTOR  [ONLINE]",
                    )
                except Exception:
                    pass

                data = {
                    "cpu": cpu,
                    "mem_pct": mem.percent,
                    "used_gb": used_gb,
                    "total_gb": total_gb,
                    "disk": disk,
                    "batt_pct": batt_pct,
                    "batt_str": batt_str,
                    "dl_kbps": dl_kbps,
                    "ul_kbps": ul_kbps,
                    "pids_count": pids_count,
                    "uptime": f"{hrs}h {mins:02d}m",
                    "active_win": self._get_active_window_title(),
                    "adm": adm,
                    "top_procs": top_procs,
                    "ports": {
                        5000: self._check_port(5000),
                        8083: self._check_port(8083),
                        8085: self._check_port(8085),
                    },
                    "agent_rows": agent_rows,
                }
            except Exception:
                pass
            finally:
                self._telemetry_busy = False
            if data and not getattr(self, '_is_closing', False):
                self._telemetry_ready.emit(data)

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_telemetry(self, data: dict):
        cpu = data["cpu"]
        mem_pct = data["mem_pct"]
        used_gb = data["used_gb"]
        total_gb = data["total_gb"]
        disk = data["disk"]
        batt_pct = data["batt_pct"]
        dl_kbps = data["dl_kbps"]
        ul_kbps = data["ul_kbps"]

        self.cpu_spark.push_value(cpu, mem_pct)
        self.lbl_cpu.setText(f"{cpu}%")
        self.bar_cpu.setValue(cpu)

        self.lbl_ram.setText(f"{used_gb}/{total_gb} GB ({int(mem_pct)}%)")
        self.bar_ram.setValue(int(mem_pct))

        self.lbl_disk.setText(f"{disk}%")
        self.bar_disk.setValue(disk)

        self.lbl_batt.setText(data["batt_str"])
        self.bar_batt.setValue(batt_pct)

        self.lbl_net_dl.setText(f"{dl_kbps/1024:.2f} MB/s" if dl_kbps >= 1024 else f"{dl_kbps:.0f} KB/s")
        self.lbl_net_ul.setText(f"{ul_kbps/1024:.2f} MB/s" if ul_kbps >= 1024 else f"{ul_kbps:.0f} KB/s")

        self.lbl_procs.setText(str(data["pids_count"]))
        self.lbl_uptime.setText(data["uptime"])
        self.lbl_active_win.setText(data["active_win"])
        if data["adm"] is not None:
            self.lbl_admin_mode.setText(data["adm"])

        # Update top_procs in-place to avoid list clear/redraw flicker
        top_procs = data["top_procs"]
        while self.proc_list.count() < len(top_procs):
            self.proc_list.addItem("")
        while self.proc_list.count() > len(top_procs):
            self.proc_list.takeItem(self.proc_list.count() - 1)
        for idx, line in enumerate(top_procs):
            item = self.proc_list.item(idx)
            if item.text() != line:
                item.setText(line)

        ports = data["ports"]
        self._apply_svc_label(self.svc_admin, ports.get(5000, False))
        self._apply_svc_label(self.svc_mobile, ports.get(8083, False))
        self._apply_svc_label(self.svc_dh, ports.get(8085, False))

        agent_rows = data["agent_rows"]
        if agent_rows and agent_rows != self._last_agent_snapshot:
            self._last_agent_snapshot = agent_rows
            self.agent_list_widget.clear()
            for row in agent_rows:
                self.agent_list_widget.addItem(row)

        load = int((cpu + mem_pct) / 2)
        self.bridge.stats_updated.emit(cpu, used_gb, disk, load)
        self.bridge.network_battery_updated.emit(round(dl_kbps / 1024, 2), round(ul_kbps / 1024, 2), batt_pct)

    @staticmethod
    def _apply_svc_label(label: QLabel, online: bool):
        if online:
            if label.text() != "ONLINE":
                label.setText("ONLINE")
                label.setStyleSheet("color: #10B981; font-size: 10px; font-weight: bold; border: none;")
        else:
            if label.text() != "OFFLINE":
                label.setText("OFFLINE")
                label.setStyleSheet("color: #64748B; font-size: 10px; font-weight: bold; border: none;")

    # ------------------------------------------------------------------
    # WINDOW & STATE LIFECYCLE (PRESERVED API)
    # ------------------------------------------------------------------
    def show_window(self):
        self._minimized_to_island = False
        if hasattr(self, 'dynamic_island'):
            self.dynamic_island.hide_island()
        self.hide()
        self.setWindowState(Qt.WindowNoState)
        self.show()
        self.raise_()
        self.activateWindow()

    def _minimize_to_island(self):
        if getattr(self, '_is_closing', False) or not self.isMinimized():
            return
        self._minimized_to_island = True
        self._minimize_ts = time.time()
        if hasattr(self, 'dynamic_island'):
            self.dynamic_island.show_island()

    def _restore_from_island(self):
        # Ignore accidental bounce within 300ms of minimizing
        if time.time() - getattr(self, '_minimize_ts', 0) < 0.3:
            return
        self.show_window()

    def changeEvent(self, event):
        if event.type() == QEvent.WindowStateChange:
            if self.isMinimized():
                QTimer.singleShot(120, self._minimize_to_island)
            elif getattr(self, '_minimized_to_island', False):
                self._minimized_to_island = False
                if hasattr(self, 'dynamic_island'):
                    self.dynamic_island.hide_island()
        super().changeEvent(event)

    def on_state_changed(self, state):
        from core.pipeline.state_manager import AssistantState
        state_name = "IDLE"
        if state == AssistantState.LISTENING: state_name = "LISTENING"
        elif state == AssistantState.THINKING: state_name = "THINKING"
        elif state == AssistantState.SPEAKING: state_name = "SPEAKING"
        elif state == AssistantState.EXECUTING: state_name = "EXECUTING"
        elif state == AssistantState.ERROR: state_name = "ERROR"
        self.internal_state_signal.emit(state_name)

    def _safe_set_state(self, state_name):
        self.core_widget.set_state(state_name)
        self.bridge.state_changed.emit(state_name)
        if hasattr(self, 'dynamic_island'):
            self.dynamic_island.set_state(state_name)

        # Highlight Neural Pipeline nodes
        active_map = {
            "LISTENING": {"VOICE", "STT"},
            "THINKING": {"INTENT", "AI BRAIN"},
            "EXECUTING": {"TOOLS", "AUTO", "WIN_OS"},
            "SPEAKING": {"AI BRAIN", "VOICE"},
        }
        active_set = active_map.get(state_name, set())
        for name, lbl in self.pipe_nodes.items():
            if name in active_set:
                lbl.setStyleSheet(
                    "padding: 4px 7px; border: 1px solid #00F0FF; "
                    "background: rgba(0, 240, 255, 0.22); color: #FFFFFF; font-size: 9.5px; font-weight: bold;"
                )
            else:
                lbl.setStyleSheet(
                    "padding: 4px 7px; border: 1px solid rgba(0, 240, 255, 0.25); "
                    "background: rgba(11, 21, 34, 210); color: #7DA2B8; font-size: 9.5px; font-weight: bold;"
                )

        if getattr(self, '_is_closing', False) or getattr(self, '_minimized_to_island', False):
            return

        if state_name in ["LISTENING", "THINKING", "SPEAKING", "EXECUTING"]:
            self.auto_hide_timer.stop()
        elif state_name == "IDLE":
            pass

    def on_persona_changed(self, persona_mode):
        self.internal_persona_signal.emit(persona_mode.name)

    def _safe_set_persona(self, p_name):
        self.lbl_persona.setText(f"MODE: {p_name}")
        self.bridge.persona_changed.emit(p_name)

    def send_chat_message(self, sender, text):
        self.internal_chat_signal.emit(sender, text)

    def _safe_send_chat(self, sender, text):
        self._append_terminal_log(f"[{sender}] {text}")
        self.bridge.chat_message_received.emit(sender, text)
        try:
            from admin_panel.server import broadcast_chat_message
            broadcast_chat_message(sender, text)
        except Exception:
            pass

    def showEvent(self, event):
        super().showEvent(event)
        self.stats_timer.start(2000)
        QTimer.singleShot(250, self.update_telemetry)
        self.log_timer.start(2500)
        QTimer.singleShot(400, self._poll_real_logs)

    def hideEvent(self, event):
        super().hideEvent(event)
        self.stats_timer.stop()
        self.log_timer.stop()

    def closeEvent(self, event):
        self._is_closing = True
        if hasattr(self, 'dynamic_island'):
            self.dynamic_island.hide_island()
            self.dynamic_island.close()
        self.auto_hide_timer.stop()
        self.stats_timer.stop()
        self.log_timer.stop()
        self.clock_timer.stop()
        if hasattr(self, 'core_widget') and hasattr(self.core_widget, 'timer'):
            self.core_widget.timer.stop()
        super().closeEvent(event)
        try:
            from core.shutdown_manager import shutdown_manager
            shutdown_manager.shutdown()
        except Exception:
            pass
        os._exit(0)
