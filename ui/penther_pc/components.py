"""
PENTHER PC — Premium Mobile-Inspired Design System & Reusable Components
Clean macOS / iOS / Linear-style PySide6 components matching the Android PENTHER app.
"""

from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


# ==============================================================================
# THEME MANAGER (Light & Dark Design Tokens)
# ==============================================================================

class ThemeManager:
    DARK = {
        "bg": "#0B0F17",
        "surface": "#111827",
        "card": "#161E2E",
        "card_hover": "#1C263B",
        "border": "#243044",
        "primary": "#38BDF8",
        "secondary": "#2563EB",
        "text": "#F8FAFC",
        "text_muted": "#94A3B8",
        "success": "#10B981",
        "warning": "#F59E0B",
        "error": "#EF4444",
        "bubble_user": "#1D4ED8",
        "bubble_ai": "#161E2E",
    }
    LIGHT = {
        "bg": "#F8FAFC",
        "surface": "#FFFFFF",
        "card": "#FFFFFF",
        "card_hover": "#F1F5F9",
        "border": "#E2E8F0",
        "primary": "#2563EB",
        "secondary": "#0284C7",
        "text": "#0F172A",
        "text_muted": "#64748B",
        "success": "#059669",
        "warning": "#D97706",
        "error": "#DC2626",
        "bubble_user": "#2563EB",
        "bubble_ai": "#F1F5F9",
    }

    ACCENTS = {
        "Blue / Cyan": ("#38BDF8", "#2563EB"),
        "Royal Gold": ("#F59E0B", "#D97706"),
        "Emerald": ("#10B981", "#059669"),
        "Crimson": ("#F43F5E", "#E11D48"),
    }

    mode: str = "DARK"
    accent_name: str = "Blue / Cyan"

    @classmethod
    def tokens(cls) -> dict:
        base = dict(cls.LIGHT if cls.mode == "LIGHT" else cls.DARK)
        prim, sec = cls.ACCENTS.get(cls.accent_name, ("#38BDF8", "#2563EB"))
        base["primary"] = prim
        base["secondary"] = sec
        return base

    @classmethod
    def build_qss(cls) -> str:
        t = cls.tokens()
        return f"""
            QWidget {{
                color: {t['text']};
                font-family: 'Segoe UI', 'Inter', sans-serif;
                font-size: 13px;
            }}
            QMainWindow, QDialog {{
                background-color: {t['bg']};
            }}
            QLabel {{
                background: transparent;
                border: none;
            }}
            QLineEdit, QTextEdit, QComboBox {{
                background-color: {t['surface']};
                color: {t['text']};
                border: 1px solid {t['border']};
                border-radius: 10px;
                padding: 8px 12px;
            }}
            QLineEdit:focus, QTextEdit:focus {{
                border: 1.5px solid {t['primary']};
            }}
            QPushButton {{
                background-color: {t['card']};
                color: {t['text']};
                border: 1px solid {t['border']};
                border-radius: 10px;
                padding: 8px 14px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {t['card_hover']};
                border-color: {t['primary']};
            }}
            QPushButton[variant="primary"] {{
                background-color: {t['secondary']};
                color: #FFFFFF;
                border: none;
            }}
            QPushButton[variant="primary"]:hover {{
                background-color: {t['primary']};
            }}
            QListWidget {{
                background-color: {t['surface']};
                color: {t['text']};
                border: 1px solid {t['border']};
                border-radius: 12px;
                padding: 6px;
                outline: none;
            }}
            QListWidget::item {{
                padding: 8px 10px;
                border-radius: 8px;
                margin-bottom: 2px;
            }}
            QListWidget::item:selected {{
                background-color: {t['card_hover']};
                color: {t['primary']};
            }}
            QProgressBar {{
                background-color: {t['surface']};
                border: 1px solid {t['border']};
                border-radius: 6px;
                height: 8px;
                text-align: center;
            }}
            QProgressBar::chunk {{
                background-color: {t['primary']};
                border-radius: 5px;
            }}
            QScrollArea {{
                background: transparent;
                border: none;
            }}
        """


# ==============================================================================
# REUSABLE CARDS & CONTAINERS
# ==============================================================================

class DashboardCard(QFrame):
    """Modern rounded card with subtle 1px hairline border."""

    def __init__(self, padding: int = 16, parent=None):
        super().__init__(parent)
        self.setObjectName("DashboardCard")
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(padding, padding, padding, padding)
        self._lay.setSpacing(10)
        self.apply_theme()

    @property
    def body(self) -> QVBoxLayout:
        return self._lay

    def apply_theme(self):
        t = ThemeManager.tokens()
        self.setStyleSheet(
            f"QFrame#DashboardCard {{ background-color: {t['card']}; "
            f"border: 1px solid {t['border']}; border-radius: 14px; }}"
        )


class StatCard(DashboardCard):
    """Clean KPI card for CPU, RAM, GPU, Battery, etc."""

    def __init__(self, title: str, initial: str = "--", accent_key: str = "primary", parent=None):
        super().__init__(padding=14, parent=parent)
        self._accent_key = accent_key
        self.lbl_title = QLabel(title)
        self.lbl_value = QLabel(initial)
        self.lbl_sub = QLabel("")
        self._lay.setSpacing(4)
        self._lay.addWidget(self.lbl_title)
        self._lay.addWidget(self.lbl_value)
        self._lay.addWidget(self.lbl_sub)
        self.apply_theme()

    def set_value(self, value: str, sub: str = ""):
        self.lbl_value.setText(value)
        self.lbl_sub.setText(sub)
        self.lbl_sub.setVisible(bool(sub))

    def apply_theme(self):
        super().apply_theme()
        if not hasattr(self, "_accent_key"):
            return
        t = ThemeManager.tokens()
        col = t.get(self._accent_key, t["primary"])
        self.lbl_title.setStyleSheet(f"color: {t['text_muted']}; font-size: 11.5px; font-weight: 600;")
        self.lbl_value.setStyleSheet(f"color: {col}; font-size: 20px; font-weight: 700;")
        self.lbl_sub.setStyleSheet(f"color: {t['text_muted']}; font-size: 11px;")


class EmptyState(QWidget):
    def __init__(self, icon_text: str, title: str, subtitle: str, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(6)
        ic = QLabel(icon_text)
        ic.setAlignment(Qt.AlignCenter)
        ic.setStyleSheet("font-size: 32px;")
        t_lbl = QLabel(title)
        t_lbl.setAlignment(Qt.AlignCenter)
        t_lbl.setStyleSheet("font-size: 15px; font-weight: 700;")
        s_lbl = QLabel(subtitle)
        s_lbl.setAlignment(Qt.AlignCenter)
        s_lbl.setWordWrap(True)
        s_lbl.setStyleSheet(f"color: {ThemeManager.tokens()['text_muted']}; font-size: 12.5px;")
        lay.addWidget(ic)
        lay.addWidget(t_lbl)
        lay.addWidget(s_lbl)


class LoadingState(QWidget):
    def __init__(self, label: str = "Processing...", parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 4)
        self.pb = QProgressBar()
        self.pb.setRange(0, 0)
        self.pb.setFixedWidth(120)
        self.lbl = QLabel(label)
        lay.addWidget(self.pb)
        lay.addWidget(self.lbl)
        lay.addStretch()


class PageContainer(QScrollArea):
    """Consistent page wrapper with heading, short description, and responsive scroll body."""

    def __init__(self, title: str, subtitle: str, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)

        host = QWidget()
        host.setStyleSheet("background: transparent;")
        self._root = QVBoxLayout(host)
        self._root.setContentsMargins(20, 14, 20, 20)
        self._root.setSpacing(14)

        self.lbl_heading = QLabel(title)
        self.lbl_sub = QLabel(subtitle)
        self.lbl_sub.setWordWrap(True)
        self._root.addWidget(self.lbl_heading)
        self._root.addWidget(self.lbl_sub)

        self.setWidget(host)
        self.apply_theme()

    @property
    def content(self) -> QVBoxLayout:
        return self._root

    def apply_theme(self):
        t = ThemeManager.tokens()
        self.lbl_heading.setStyleSheet(f"color: {t['text']}; font-size: 20px; font-weight: 700;")
        self.lbl_sub.setStyleSheet(f"color: {t['text_muted']}; font-size: 12.5px;")


class SettingsPanel(DashboardCard):
    """Reusable grouped settings card."""

    def __init__(self, title: str, parent=None):
        super().__init__(padding=16, parent=parent)
        self._title = QLabel(title)
        self._lay.addWidget(self._title)
        self.apply_theme()

    def apply_theme(self):
        super().apply_theme()
        if not hasattr(self, "_accent_key"):
            return
        t = ThemeManager.tokens()
        if hasattr(self, "_title"):
            self._title.setStyleSheet(f"color: {t['text']}; font-size: 14px; font-weight: 700;")


# ==============================================================================
# NOTIFICATION BANNER & NOTIFICATION CENTER
# ==============================================================================

class NotificationBanner(QWidget):
    """Subtle macOS-style floating toast notification."""

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setFixedSize(400, 70)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        self._box = QFrame()
        bl = QHBoxLayout(self._box)
        bl.setContentsMargins(14, 8, 10, 8)
        self._lbl = QLabel("")
        self._lbl.setWordWrap(True)
        bl.addWidget(self._lbl, 1)

        btn_x = QPushButton("✕")
        btn_x.setFixedSize(24, 24)
        btn_x.clicked.connect(self.hide)
        bl.addWidget(btn_x)
        lay.addWidget(self._box)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_toast(self, title: str, message: str):
        t = ThemeManager.tokens()
        self._box.setStyleSheet(
            f"QFrame {{ background-color: {t['card']}; border: 1px solid {t['primary']}; border-radius: 12px; }}"
        )
        self._lbl.setText(f"<b style='color:{t['primary']}'>{title}</b><br><span style='color:{t['text']}'>{message}</span>")
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(geo.right() - self.width() - 20, geo.top() + 20)
        self.show()
        self._timer.start(4000)


class NotificationCenter(QDialog):
    def __init__(self, items: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Notification Center")
        self.resize(440, 360)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.addWidget(QLabel("Recent Notifications & System Alerts"))
        lw = QListWidget()
        if not items:
            lw.addItem("No notifications yet.")
        else:
            for it in items:
                lw.addItem(it)
        lay.addWidget(lw, 1)
        btn = QPushButton("Close")
        btn.clicked.connect(self.accept)
        lay.addWidget(btn)


# ==============================================================================
# APP SIDEBAR & APP HEADER
# ==============================================================================

class AppSidebar(QFrame):
    nav_selected = Signal(int)

    def __init__(self, nav_items: list[tuple[str, str, int]], logo_path: str, parent=None):
        super().__init__(parent)
        self.setObjectName("AppSidebar")
        self.expanded = True
        self._buttons: list[QPushButton] = []
        self._active_idx = 0
        self.setFixedWidth(236)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 14, 12, 12)
        root.setSpacing(10)

        # Brand Row
        top = QHBoxLayout()
        self.lbl_logo = QLabel()
        self.lbl_logo.setFixedSize(34, 34)
        if logo_path:
            self.lbl_logo.setPixmap(QPixmap(logo_path).scaled(34, 34, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        top.addWidget(self.lbl_logo)

        self.lbl_name = QLabel("PENTHER")
        self.lbl_name.setStyleSheet("font-size: 16px; font-weight: 800; letter-spacing: 0.8px;")
        top.addWidget(self.lbl_name, 1)

        self.btn_toggle = QPushButton("☰")
        self.btn_toggle.setFixedSize(32, 32)
        self.btn_toggle.setToolTip("Collapse / Expand Sidebar")
        self.btn_toggle.clicked.connect(self.toggle_expand)
        top.addWidget(self.btn_toggle)
        root.addLayout(top)

        # Scrollable nav list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        host = QWidget()
        host.setStyleSheet("background: transparent;")
        col = QVBoxLayout(host)
        col.setContentsMargins(0, 4, 0, 4)
        col.setSpacing(4)

        for icon_txt, label, idx in nav_items:
            b = QPushButton(f"  {icon_txt}   {label}")
            b.setProperty("ic", icon_txt)
            b.setProperty("lb", label)
            b.setMinimumHeight(36)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, i=idx: self.nav_selected.emit(i))
            col.addWidget(b)
            self._buttons.append(b)
        col.addStretch()
        scroll.setWidget(host)
        root.addWidget(scroll, 1)
        self.apply_theme()

    def toggle_expand(self):
        self.expanded = not self.expanded
        self.setFixedWidth(236 if self.expanded else 68)
        self.lbl_name.setVisible(self.expanded)
        for b in self._buttons:
            ic, lb = b.property("ic"), b.property("lb")
            b.setText(f"  {ic}   {lb}" if self.expanded else f"  {ic}")

    def set_active(self, idx: int):
        self._active_idx = idx
        self.apply_theme()

    def apply_theme(self):
        t = ThemeManager.tokens()
        self.setStyleSheet(
            f"QFrame#AppSidebar {{ background-color: {t['surface']}; "
            f"border-right: 1px solid {t['border']}; }}"
        )
        for i, b in enumerate(self._buttons):
            if i == self._active_idx:
                b.setStyleSheet(
                    f"QPushButton {{ background-color: {t['card_hover']}; color: {t['primary']}; "
                    f"border: 1px solid {t['primary']}; border-radius: 10px; text-align: left; padding: 6px 10px; font-weight: 700; }}"
                )
            else:
                b.setStyleSheet(
                    f"QPushButton {{ background: transparent; color: {t['text_muted']}; "
                    f"border: none; border-radius: 10px; text-align: left; padding: 6px 10px; font-weight: 600; }}"
                    f"QPushButton:hover {{ background-color: {t['card']}; color: {t['text']}; }}"
                )


class AppHeader(QFrame):
    search_submitted = Signal(str)
    theme_toggled = Signal()
    notifications_clicked = Signal()
    settings_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("AppHeader")
        self.setFixedHeight(60)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(20, 8, 20, 8)
        lay.setSpacing(12)

        self.lbl_title = QLabel("Dashboard")
        self.lbl_title.setStyleSheet("font-size: 18px; font-weight: 700;")
        lay.addWidget(self.lbl_title)

        self.search_in = QLineEdit()
        self.search_in.setPlaceholderText("Global search or command (Ctrl+K)...")
        self.search_in.setMaximumWidth(320)
        self.search_in.returnPressed.connect(self._emit_search)
        lay.addWidget(self.search_in)
        lay.addStretch()

        self.lbl_ai = QLabel("● AI Online")
        self.lbl_mic = QLabel("🎙 Mic Ready")
        lay.addWidget(self.lbl_ai)
        lay.addWidget(self.lbl_mic)

        self.btn_notif = QPushButton("🔔")
        self.btn_notif.setToolTip("Notification Center")
        self.btn_notif.setFixedSize(36, 36)
        self.btn_notif.clicked.connect(self.notifications_clicked.emit)
        lay.addWidget(self.btn_notif)

        self.btn_theme = QPushButton("☀ Light")
        self.btn_theme.setToolTip("Switch Light / Dark Theme")
        self.btn_theme.clicked.connect(self.theme_toggled.emit)
        lay.addWidget(self.btn_theme)

        self.btn_settings = QPushButton("⚙")
        self.btn_settings.setToolTip("Settings")
        self.btn_settings.setFixedSize(36, 36)
        self.btn_settings.clicked.connect(self.settings_clicked.emit)
        lay.addWidget(self.btn_settings)

        self.apply_theme()

    def _emit_search(self):
        q = self.search_in.text().strip()
        if q:
            self.search_in.clear()
            self.search_submitted.emit(q)

    def apply_theme(self):
        t = ThemeManager.tokens()
        self.setStyleSheet(
            f"QFrame#AppHeader {{ background-color: {t['surface']}; border-bottom: 1px solid {t['border']}; }}"
        )
        self.lbl_ai.setStyleSheet(f"color: {t['success']}; font-size: 12px; font-weight: 600;")
        self.lbl_mic.setStyleSheet(f"color: {t['text_muted']}; font-size: 12px; font-weight: 600;")
        self.btn_theme.setText("☀ Light" if ThemeManager.mode == "DARK" else "🌙 Dark")


# ==============================================================================
# MODERN AI CHAT PANEL (Matched to Android PENTHER Chat Bubbles)
# ==============================================================================

class AIChatPanel(DashboardCard):
    """Modern mobile-matched AI chat workspace with message bubbles, attachments & mic."""

    message_submitted = Signal(str)
    mic_clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(padding=14, parent=parent)
        self._attached_file: str | None = None

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self._msg_host = QWidget()
        self._msg_host.setStyleSheet("background: transparent;")
        self._msg_col = QVBoxLayout(self._msg_host)
        self._msg_col.setContentsMargins(4, 4, 4, 4)
        self._msg_col.setSpacing(10)
        self._msg_col.addStretch()
        self.scroll.setWidget(self._msg_host)
        self._lay.addWidget(self.scroll, 1)

        self.loading = LoadingState("PENTHER is thinking...")
        self.loading.setVisible(False)
        self._lay.addWidget(self.loading)

        # Bottom pill-style input bar
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.btn_attach = QPushButton("📎")
        self.btn_attach.setFixedSize(38, 38)
        self.btn_attach.setToolTip("Attach file context")
        self.btn_attach.clicked.connect(self._pick_attachment)
        bar.addWidget(self.btn_attach)

        self.btn_mic = QPushButton("🎙")
        self.btn_mic.setFixedSize(38, 38)
        self.btn_mic.setProperty("variant", "primary")
        self.btn_mic.setToolTip("Voice Input")
        self.btn_mic.clicked.connect(self.mic_clicked.emit)
        bar.addWidget(self.btn_mic)

        self.input = QLineEdit()
        self.input.setPlaceholderText("Ask in Gujarati, Hindi or English...")
        self.input.returnPressed.connect(self._send)
        bar.addWidget(self.input, 1)

        self.btn_send = QPushButton("Send ➤")
        self.btn_send.setProperty("variant", "primary")
        self.btn_send.clicked.connect(self._send)
        bar.addWidget(self.btn_send)
        self._lay.addLayout(bar)

    def _pick_attachment(self):
        p, _ = QFileDialog.getOpenFileName(self, "Attach File", "")
        if p:
            self._attached_file = p
            self.input.setPlaceholderText(f"Attached: {p.split('/')[-1].split('\\')[-1]} — type your question...")

    def _send(self):
        txt = self.input.text().strip()
        if not txt and not self._attached_file:
            return
        if self._attached_file:
            txt = f"{txt} [File: {self._attached_file}]".strip()
            self._attached_file = None
            self.input.setPlaceholderText("Ask in Gujarati, Hindi or English...")
        self.input.clear()
        self.message_submitted.emit(txt)

    def add_message(self, sender: str, text: str, is_user: bool):
        t = ThemeManager.tokens()
        row = QHBoxLayout()
        bubble = QFrame()
        bl = QVBoxLayout(bubble)
        bl.setContentsMargins(14, 10, 14, 10)
        bl.setSpacing(4)

        if not is_user:
            tag = QLabel(sender.upper())
            tag.setStyleSheet(f"color: {t['warning']}; font-size: 10px; font-weight: 700;")
            bl.addWidget(tag)

        body = QLabel(text)
        body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextSelectableByMouse)
        body.setStyleSheet(f"color: {'#FFFFFF' if is_user else t['text']}; font-size: 13px;")
        bl.addWidget(body)

        bubble.setMaximumWidth(640)
        if is_user:
            bubble.setStyleSheet(
                f"QFrame {{ background-color: {t['bubble_user']}; border-radius: 14px; border: none; }}"
            )
            row.addStretch()
            row.addWidget(bubble)
        else:
            bubble.setStyleSheet(
                f"QFrame {{ background-color: {t['bubble_ai']}; border: 1px solid {t['border']}; border-radius: 14px; }}"
            )
            row.addWidget(bubble)
            row.addStretch()

        self._msg_col.insertLayout(self._msg_col.count() - 1, row)
        QTimer.singleShot(30, lambda: self.scroll.verticalScrollBar().setValue(self.scroll.verticalScrollBar().maximum()))
