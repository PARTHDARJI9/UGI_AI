"""
PENTHER PC — Premium Mobile-Inspired Windows Desktop Application
Clean, modern macOS/iOS/Linear-inspired PySide6 UI matching the Android PENTHER app.
Preserves all existing backend services, AI Brain, Gesture AI, Security & Mobile Bridge.
"""

import ctypes
import json
import os
import sys

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from ui.penther_pc.ai_brain import AiBrain
from ui.penther_pc.components import (
    AppHeader,
    AppSidebar,
    NotificationBanner,
    NotificationCenter,
    ThemeManager,
)
from ui.penther_pc.gesture_engine import GestureEngine
from ui.penther_pc.pages_nexus import PentherNexusPage
from ui.penther_pc.pages_redesign import (
    AgentsPage,
    AutomationPage,
    DashboardPage,
    GesturePage,
    HybridControlPage,
    VisionPage,
    VoiceAiPage,
)
from ui.penther_pc.pages_redesign_2 import (
    DesktopRemotePage,
    FileIntelligencePage,
    MemoryVaultPage,
    SecurityVaultPage,
    SettingsPermissionsPage,
    SmartPlannerPage,
    TasksRemindersPage,
    TelemetryPage,
)
from ui.penther_pc.services import (
    PersistenceService,
    SecurityVaultService,
    SpecialistAgentsService,
    SystemTelemetryService,
    VoiceService,
    WindowsControlService,
)
from ui.penther_pc.theme import FloatingPcAvatar, PcEdgeGlowOverlay, resource_path

NAV_ITEMS = [
    ("🏠", "Dashboard", 0),
    ("🎙", "Neural Voice AI", 1),
    ("👁", "Vision Center", 2),
    ("🖐", "Gesture Control", 3),
    ("⚡", "Hybrid Control", 4),
    ("🤖", "Automation Center", 5),
    ("🧠", "Specialist Agents", 6),
    ("🔐", "Security & Vault", 7),
    ("💾", "Memory Vault", 8),
    ("📅", "Smart Planner", 9),
    ("✅", "Tasks & Reminders", 10),
    ("📁", "File Intelligence", 11),
    ("📡", "Desktop Remote", 12),
    ("📊", "Live PC Telemetry", 13),
    ("⚙", "Settings", 14),
    ("🌌", "PENTHER Nexus", 15),
]


class PentherPcWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PENTHER — AI Desktop Assistant")
        self.resize(1366, 780)
        self.setMinimumSize(1040, 680)

        self.store = PersistenceService()
        ThemeManager.mode = self.store.state.get("ui_mode", "DARK")
        ThemeManager.accent_name = self.store.state.get("ui_accent", "Blue / Cyan")

        self.security = SecurityVaultService(self.store)
        self.voice = VoiceService(self.store)
        self.brain = AiBrain(self.store)
        self.gesture_engine = GestureEngine()
        self.agents = SpecialistAgentsService(self.store, self.security)

        self.icon_ico = resource_path(os.path.join("assets", "penther_logo.ico"))
        self.icon_png = resource_path(os.path.join("assets", "ugi_logo.png"))
        icon_path = self.icon_ico if os.path.exists(self.icon_ico) else self.icon_png
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.last_external_window = {"title": "Desktop", "process": "explorer.exe", "hwnd": 0}
        self._gpu_cache = SystemTelemetryService.get_gpu_summary()
        self._notified_keys = set()
        self._notif_log: list[str] = []
        self._last_mobile_conn_ts = 0.0

        self.toast = NotificationBanner()
        self.edge_glow = PcEdgeGlowOverlay()
        self.floating_avatar = FloatingPcAvatar()
        self.floating_avatar.quick_command_requested.connect(self._on_avatar_tap)
        self.floating_avatar.screen_explain_requested.connect(self._explain_screen)
        self.floating_avatar.automation_requested.connect(lambda: self._switch_page(5))
        self.floating_avatar.open_main_requested.connect(self._bring_to_front)
        self.floating_avatar.hide_requested.connect(lambda: self._set_floating_avatar(False))

        self._build_ui()
        self._apply_theme_all()
        self._setup_shortcuts()
        self._switch_page(0)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(2000)
        self._tick()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = AppSidebar(NAV_ITEMS, self.icon_png if os.path.exists(self.icon_png) else "")
        self.sidebar.nav_selected.connect(self._switch_page)
        root.addWidget(self.sidebar)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)

        self.header = AppHeader()
        self.header.search_submitted.connect(self._run_global_command)
        self.header.theme_toggled.connect(self._toggle_theme)
        self.header.notifications_clicked.connect(self._open_notif_center)
        self.header.settings_clicked.connect(lambda: self._switch_page(14))
        right.addWidget(self.header)

        self.stack = QStackedWidget()
        self.p_dash = DashboardPage(self.store)
        self.p_voice = VoiceAiPage(self.store, self.voice, self.brain)
        self.p_vision = VisionPage(self.store)
        self.p_gesture = GesturePage(self.gesture_engine)
        self.p_hybrid = HybridControlPage(self.gesture_engine, self.p_voice.start_mic)
        self.p_auto = AutomationPage(self.store, self._notify)
        self.p_agents = AgentsPage(self.agents)
        self.p_sec = SecurityVaultPage(self.store, self.security)
        self.p_mem = MemoryVaultPage(self.security)
        self.p_plan = SmartPlannerPage(self.store)
        self.p_tasks = TasksRemindersPage(self.store, self._notify)
        self.p_files = FileIntelligencePage()
        self.p_remote = DesktopRemotePage(self.store)
        self.p_telem = TelemetryPage()
        self.p_settings = SettingsPermissionsPage(self.store, self._notify)
        self.p_nexus = PentherNexusPage(self.store, self.brain, self.voice, self.gesture_engine)

        self._pages = [
            self.p_dash, self.p_voice, self.p_vision, self.p_gesture,
            self.p_hybrid, self.p_auto, self.p_agents, self.p_sec,
            self.p_mem, self.p_plan, self.p_tasks, self.p_files,
            self.p_remote, self.p_telem, self.p_settings, self.p_nexus,
        ]
        for p in self._pages:
            self.stack.addWidget(p)

        self.p_nexus.navigate_requested.connect(self._switch_page)

        self.p_dash.navigate_requested.connect(self._switch_page)
        self.p_dash.command_submitted.connect(self._run_global_command)
        self.p_voice.brain_action.connect(self._handle_brain_action)
        self.p_voice.command_done.connect(self.p_dash.refresh_lists)
        self.p_sec.vault_state_changed.connect(self.p_mem.refresh)
        self.p_remote.command_requested.connect(self._run_global_command)
        self.p_settings.theme_changed.connect(self._apply_theme_all)
        self.p_settings.avatar_toggled.connect(self._set_floating_avatar)

        right.addWidget(self.stack, 1)
        root.addLayout(right, 1)

    def _setup_shortcuts(self):
        for i in range(9):
            sc = QShortcut(QKeySequence(f"Ctrl+{i+1}"), self)
            sc.activated.connect(lambda idx=i: self._switch_page(idx))
        QShortcut(QKeySequence("Ctrl+K"), self).activated.connect(self.header.search_in.setFocus)

    def _apply_theme_all(self):
        self.setStyleSheet(ThemeManager.build_qss())
        self.sidebar.apply_theme()
        self.header.apply_theme()
        for p in self._pages:
            p.apply_theme()
            for child in p.findChildren(QWidget):
                if hasattr(child, "apply_theme"):
                    child.apply_theme()

    def _toggle_theme(self):
        ThemeManager.mode = "LIGHT" if ThemeManager.mode == "DARK" else "DARK"
        self.store.state["ui_mode"] = ThemeManager.mode
        self.store.save()
        self._apply_theme_all()

    def _switch_page(self, idx: int):
        if 0 <= idx < self.stack.count():
            self.stack.setCurrentIndex(idx)
            self.sidebar.set_active(idx)
            self.header.lbl_title.setText(NAV_ITEMS[idx][1])
            if idx == 0:
                self.p_dash.refresh_lists()
            elif idx == 8:
                self.p_mem.refresh()

    def _notify(self, title: str, msg: str):
        self._notif_log.insert(0, f"{title}: {msg}")
        del self._notif_log[30:]
        if self.store.state.get("smart_notify", True):
            self.toast.show_toast(title, msg)

    def _open_notif_center(self):
        NotificationCenter(self._notif_log, self).exec()

    def _set_floating_avatar(self, on: bool):
        if on:
            self.floating_avatar.show()
            self._notify("AI Avatar", "Floating AI Avatar enabled across Windows.")
        else:
            self.floating_avatar.hide()

    def _on_avatar_tap(self):
        self.edge_glow.flash(2200)
        self._bring_to_front()
        self._switch_page(1)
        self.p_voice.chat.input.setFocus()

    def _bring_to_front(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _explain_screen(self):
        g = WindowsControlService.build_screen_guidance(self.last_external_window)
        self.p_vision.show_screen_guidance(g)
        self._switch_page(2)
        self._notify("Screen Understanding", g.splitlines()[0])

    def _run_global_command(self, cmd: str):
        self._switch_page(1)
        self.p_voice.process_command(cmd)

    def _handle_brain_action(self, action: str):
        if action == "start_gesture":
            self._switch_page(3)
            if not self.gesture_engine.active:
                self.p_gesture.toggle_start()
        elif action == "stop_gesture":
            if self.gesture_engine.active:
                self.p_gesture.toggle_start()
        elif action == "hybrid_click":
            self.gesture_engine.hybrid_click()
        elif action == "open_file_intel":
            self._switch_page(11)
        elif action == "screen_ai":
            self._explain_screen()

    def _tick(self):
        info = WindowsControlService.get_foreground_window_info()
        proc = info.get("process", "").lower()
        if "python" not in proc and "penther" not in proc and "penther" not in info.get("title", "").lower():
            self.last_external_window = info

        snap = SystemTelemetryService.snapshot()
        self.p_dash.update_telemetry(snap, self._gpu_cache)
        self.p_telem.update_stats(snap, refresh_procs=(self.stack.currentIndex() == 13))

        bat = snap["battery_pct"]
        if bat is not None and bat < 20 and not snap["battery_charging"] and "bat_low" not in self._notified_keys:
            self._notified_keys.add("bat_low")
            self._notify("Low Battery", f"Laptop battery is at {bat}%.")
        elif bat is not None and bat >= 25:
            self._notified_keys.discard("bat_low")

        try:
            conn_file = os.path.join(os.path.expanduser("~"), ".penther_pc", "last_connected.json")
            if os.path.exists(conn_file):
                with open(conn_file, "r", encoding="utf-8") as cf:
                    cdata = json.load(cf)
                ts = float(cdata.get("ts", 0.0))
                if ts > self._last_mobile_conn_ts and self._last_mobile_conn_ts > 0:
                    self._notify("Connection Successful", f"{cdata.get('device', 'PENTHER Mobile')} connected!")
                self._last_mobile_conn_ts = max(self._last_mobile_conn_ts, ts)
        except Exception:
            pass

    def closeEvent(self, event):
        self.gesture_engine.stop()
        super().closeEvent(event)


def main():
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PENTHER.PC.CommandCenter.1.0")
        except Exception:
            pass
    app = QApplication(sys.argv)
    ico = resource_path(os.path.join("assets", "penther_logo.ico"))
    if os.path.exists(ico):
        app.setWindowIcon(QIcon(ico))
    win = PentherPcWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
