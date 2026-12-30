"""
PENTHER / UGI Theme Tokens & Reusable Sci-Fi HUD Widgets
Matched to ugi_mobile (lib/core/theme/ugi_theme.dart & hud_widgets.dart).
"""

import math
import os
import sys

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QFont,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QWidget,
)


def resource_path(rel_path: str) -> str:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, rel_path)


class UgiTheme:
    BACKGROUND = "#05070A"
    SURFACE = "#0A0F16"
    SURFACE_LIGHT = "#101824"
    SURFACE_BORDER = "#1B2B3C"

    CYAN = "#5EEBFF"
    ROSE = "#FF2E4D"
    AMBER = "#FFB020"
    EMERALD = "#2EE6A6"
    PURPLE = "#8B6BFF"

    TEXT_PRIMARY = "#EAF6FF"
    TEXT_SECONDARY = "#B4CCE0"
    TEXT_MUTED = "#6B7C8F"

    PRESETS = {
        "CYBER CYAN": "#5EEBFF",
        "ROYAL GOLD": "#FFB020",
        "CRIMSON RED": "#FF2E4D",
        "EMERALD": "#2EE6A6",
        "SUN ORB": "#FF8C1A",
    }

    current_accent: str = "#5EEBFF"
    current_preset: str = "CYBER CYAN"
    mode: str = "DARK"
    animations_enabled: bool = True

    @classmethod
    def set_preset(cls, name: str):
        if name in cls.PRESETS:
            cls.current_preset = name
            cls.current_accent = cls.PRESETS[name]

    @classmethod
    def set_mode(cls, mode: str):
        if mode in ("DARK", "LIGHT"):
            cls.mode = mode


class HudBackgroundWidget(QWidget):
    """Near-black #05070A void with '+' grid marks and subtle curved HUD arcs."""

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        bg_hex = "#F1F5F9" if UgiTheme.mode == "LIGHT" else UgiTheme.BACKGROUND
        p.fillRect(self.rect(), QColor(bg_hex))

        w, h = self.width(), self.height()
        acc = QColor(UgiTheme.current_accent)

        glow = QRadialGradient(w * 0.55, h * 0.25, max(w, h) * 0.45)
        g0 = QColor(acc)
        g0.setAlpha(18)
        glow.setColorAt(0.0, g0)
        glow.setColorAt(1.0, QColor(5, 7, 10, 0))
        p.fillRect(self.rect(), glow)

        grid_c = QColor(acc)
        grid_c.setAlpha(18)
        p.setPen(QPen(grid_c, 1.0))
        step = 48
        for x in range(24, w, step):
            for y in range(24, h, step):
                p.drawLine(x - 3, y, x + 3, y)
                p.drawLine(x, y - 3, x, y + 3)

        arc_c = QColor(acc)
        arc_c.setAlpha(16)
        p.setPen(QPen(arc_c, 1.0))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPointF(w * 0.58, h * 0.35), 260, 260)
        p.drawEllipse(QPointF(w * 0.58, h * 0.35), 390, 390)


class HudPanel(QFrame):
    """Cut-corner sci-fi HUD panel with 1px border & corner brackets."""

    def __init__(self, border_color: str | None = None, cut_size: int = 10, parent=None):
        super().__init__(parent)
        self._fixed_color = border_color
        self._cut = cut_size
        self.setAttribute(Qt.WA_TranslucentBackground, True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = float(self.width()), float(self.height())
        c = float(self._cut)
        col = QColor(self._fixed_color or UgiTheme.current_accent)

        path = QPainterPath()
        path.moveTo(c, 0)
        path.lineTo(w - 1, 0)
        path.lineTo(w - 1, h - c)
        path.lineTo(w - c, h - 1)
        path.lineTo(0, h - 1)
        path.lineTo(0, c)
        path.closeSubpath()

        fill_c = QColor(255, 255, 255, 238) if UgiTheme.mode == "LIGHT" else QColor(10, 15, 22, 232)
        p.fillPath(path, fill_c)
        b = QColor(col)
        b.setAlpha(85)
        p.setPen(QPen(b, 1.0))
        p.drawPath(path)

        br = QColor(col)
        br.setAlpha(230)
        p.setPen(QPen(br, 1.8))
        blen = 10.0
        p.drawLine(QPointF(w - blen, 1), QPointF(w - 1, 1))
        p.drawLine(QPointF(w - 1, 1), QPointF(w - 1, blen))
        p.drawLine(QPointF(1, h - blen), QPointF(1, h - 1))
        p.drawLine(QPointF(1, h - 1), QPointF(blen, h - 1))


class HolographicOrbWidget(QWidget):
    """Animated UGI Holographic Orb with rotating orbital rings."""

    clicked = Signal()

    def __init__(self, size: int = 128, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setCursor(Qt.PointingHandCursor)
        self._phase = 0.0
        self._active = False
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(35)

    def set_active(self, active: bool):
        self._active = active
        self.update()

    def _tick(self):
        if not self.isVisible() or not UgiTheme.animations_enabled:
            return
        self._phase = (self._phase + (0.032 if self._active else 0.012)) % 1.0
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        r_outer = min(w, h) / 2.0 - 8.0
        acc = QColor(UgiTheme.EMERALD if self._active else UgiTheme.current_accent)

        p.setPen(QPen(acc, 2.0))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(cx - r_outer, cy - r_outer, r_outer * 2, r_outer * 2), int(self._phase * 360 * 16), 240 * 16)

        r_mid = r_outer * 0.78
        p.setPen(QPen(QColor("#1D9BF0"), 1.6))
        p.drawArc(QRectF(cx - r_mid, cy - r_mid, r_mid * 2, r_mid * 2), int(-self._phase * 360 * 16), 200 * 16)

        pulse = 0.93 + 0.07 * math.sin(self._phase * 2 * math.pi)
        r_core = r_outer * 0.50 * pulse
        grad = QRadialGradient(cx, cy, r_core)
        grad.setColorAt(0.0, QColor("#EAF6FF"))
        grad.setColorAt(0.45, acc)
        grad.setColorAt(1.0, QColor(acc.red(), acc.green(), acc.blue(), 15))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(grad))
        p.drawEllipse(QPointF(cx, cy), r_core, r_core)


class PcEdgeGlowOverlay(QWidget):
    """Full-screen non-clickable Apple Intelligence Edge-Glow border on Windows."""

    def __init__(self):
        super().__init__(
            None,
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowTransparentForInput,
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self._angle = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    def flash(self, duration_ms: int = 3200):
        screen = QApplication.primaryScreen()
        if screen:
            self.setGeometry(screen.geometry())
        self._timer.start(30)
        self.show()
        self._hide_timer.start(duration_ms)

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def _tick(self):
        self._angle = (self._angle + 4.0) % 360.0
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        grad = QConicalGradient(w / 2.0, h / 2.0, self._angle)
        grad.setColorAt(0.0, QColor(UgiTheme.current_accent))
        grad.setColorAt(0.3, QColor("#0077FF"))
        grad.setColorAt(0.6, QColor("#8B6BFF"))
        grad.setColorAt(0.8, QColor("#FF2E4D"))
        grad.setColorAt(1.0, QColor(UgiTheme.current_accent))
        p.setPen(QPen(QBrush(grad), 12))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(6, 6, w - 12, h - 12), 20, 20)


class PcSmartNotifyBanner(QWidget):
    """Mini floating AI Smart Notification banner at top-center of Windows screen."""

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setFixedSize(440, 66)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        self._container = QFrame()
        self._container.setStyleSheet(
            "QFrame { background-color: rgba(7, 11, 18, 242); border: 1px solid #5EEBFF; border-radius: 14px; }"
        )
        c_layout = QHBoxLayout(self._container)
        c_layout.setContentsMargins(12, 6, 10, 6)
        self._lbl = QLabel("")
        self._lbl.setStyleSheet("color: #EAF6FF; font-family: 'Segoe UI'; font-size: 12px; border: none;")
        self._lbl.setWordWrap(True)
        c_layout.addWidget(self._lbl, 1)

        btn_close = QPushButton("✕")
        btn_close.setFixedSize(22, 22)
        btn_close.setStyleSheet("QPushButton { color: #6B7C8F; background: transparent; border: none; }")
        btn_close.clicked.connect(self.hide)
        c_layout.addWidget(btn_close)
        layout.addWidget(self._container)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)

    def show_message(self, title: str, message: str):
        acc = UgiTheme.current_accent
        self._container.setStyleSheet(
            f"QFrame {{ background-color: rgba(7, 11, 18, 242); border: 1px solid {acc}; border-radius: 14px; }}"
        )
        self._lbl.setText(f"<b style='color:{acc}'>{title}</b><br>{message}")
        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(geo.x() + (geo.width() - self.width()) // 2, geo.y() + 16)
        self.show()
        self._hide_timer.start(4500)


class FloatingPcAvatar(QWidget):
    """Floating AI Character that stays on top of EVERY Windows application."""

    quick_command_requested = Signal()
    screen_explain_requested = Signal()
    automation_requested = Signal()
    open_main_requested = Signal()
    hide_requested = Signal()

    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(72, 72)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("PENTHER AI Avatar (Click: Ask AI | Right-Click: Menu | Drag: Move)")
        self._phase = 0.0
        self._drag_pos = None
        self._moved = False

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(35)

        screen = QApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(geo.right() - 96, geo.center().y() - 36)

    def _tick(self):
        if not self.isVisible() or not UgiTheme.animations_enabled:
            return
        self._phase = (self._phase + 0.015) % 1.0
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._moved = False
        elif event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and (event.buttons() & Qt.LeftButton):
            new_pos = event.globalPosition().toPoint() - self._drag_pos
            if (new_pos - self.pos()).manhattanLength() > 4:
                self._moved = True
                self.move(new_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and not self._moved:
            self.quick_command_requested.emit()
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def _show_context_menu(self, global_pos: QPoint):
        menu = QMenu(self)
        acc = UgiTheme.current_accent
        menu.setStyleSheet(
            f"QMenu {{ background-color: #090E17; color: #EAF6FF; border: 1px solid {acc}; }}"
            f"QMenu::item:selected {{ background-color: #16324A; color: {acc}; }}"
        )
        act_explain = menu.addAction("👁 Explain Active Window (Screen AI)")
        act_auto = menu.addAction("⚡ AI Task Automation (Approval)")
        act_open = menu.addAction("↗ Open PENTHER PC")
        menu.addSeparator()
        act_hide = menu.addAction("✕ Hide Floating Avatar")

        chosen = menu.exec(global_pos)
        if chosen == act_explain:
            self.screen_explain_requested.emit()
        elif chosen == act_auto:
            self.automation_requested.emit()
        elif chosen == act_open:
            self.open_main_requested.emit()
        elif chosen == act_hide:
            self.hide_requested.emit()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        radius = 28.0
        acc = QColor(UgiTheme.current_accent)

        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#F0080D16"))
        p.drawEllipse(QPoint(int(cx), int(cy)), int(radius), int(radius))

        grad = QConicalGradient(cx, cy, self._phase * 360.0)
        grad.setColorAt(0.0, acc)
        grad.setColorAt(0.5, QColor("#0077FF"))
        grad.setColorAt(0.75, QColor("#8B6BFF"))
        grad.setColorAt(1.0, acc)
        p.setPen(QPen(QBrush(grad), 2.5))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QPoint(int(cx), int(cy)), int(radius), int(radius))

        blink = math.sin(self._phase * 2.0 * math.pi)
        eye_h = 2.0 if blink > 0.94 else 7.0
        p.setPen(Qt.NoPen)
        p.setBrush(acc)
        p.drawRoundedRect(QRectF(cx - 11, cy - 4 - eye_h / 2, 6, eye_h), 2, 2)
        p.drawRoundedRect(QRectF(cx + 5, cy - 4 - eye_h / 2, 6, eye_h), 2, 2)

        p.setPen(QPen(acc, 2.0, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(cx - 9, cy + 1, 18, 10), 200 * 16, 140 * 16)
