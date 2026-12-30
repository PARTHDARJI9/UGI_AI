"""
PENTHER PC — Particle Jarvis Desktop Overlay
Lightweight 30 FPS translucent floating particle orb for the Windows desktop
with drag-to-move, right-click Personality Mode switcher, and quick-command input.
"""

from __future__ import annotations

import math
import random
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QRadialGradient
from PySide6.QtWidgets import QInputDialog, QMenu, QWidget


class ParticleOrbOverlay(QWidget):
    """Floating particle-based Jarvis orb overlay."""

    def __init__(self, ai_brain=None, on_reply=None, parent=None):
        super().__init__(parent)
        self.ai_brain = ai_brain
        self.on_reply = on_reply
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.resize(130, 130)

        self._drag_pos: QPoint | None = None
        self._phase = 0.0
        self._speaking = False
        self._particles = [
            {
                "angle": random.uniform(0, math.tau),
                "radius": random.uniform(24, 50),
                "speed": random.uniform(0.02, 0.06),
                "size": random.uniform(2.0, 4.2),
            }
            for _ in range(36)
        ]

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)  # ~30 FPS, low CPU

    def set_speaking(self, active: bool):
        self._speaking = active

    def _tick(self):
        self._phase += 0.12 if self._speaking else 0.05
        for p in self._particles:
            p["angle"] = (p["angle"] + p["speed"] * (1.8 if self._speaking else 1.0)) % math.tau
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2
        pulse = 4.0 * math.sin(self._phase)

        # Core glow
        core_r = 22 + pulse
        grad = QRadialGradient(cx, cy, core_r * 1.8)
        grad.setColorAt(0.0, QColor(224, 247, 255, 240))
        grad.setColorAt(0.5, QColor(56, 189, 248, 190))
        grad.setColorAt(1.0, QColor(37, 99, 235, 0))
        painter.setBrush(grad)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(int(cx - core_r * 1.8), int(cy - core_r * 1.8), int(core_r * 3.6), int(core_r * 3.6))

        # Orbiting particles
        for p in self._particles:
            r = p["radius"] + (pulse * 0.6)
            x = cx + r * math.cos(p["angle"])
            y = cy + r * math.sin(p["angle"])
            painter.setBrush(QColor(125, 211, 252, 210))
            s = p["size"]
            painter.drawEllipse(int(x - s / 2), int(y - s / 2), int(s), int(s))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        elif event.button() == Qt.MouseButton.RightButton:
            self._show_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseDoubleClickEvent(self, event):
        if self.ai_brain is None:
            return
        text, ok = QInputDialog.getText(self, "PENTHER AI", "કંઈ પણ પૂછો (Gujarati / English):")
        if ok and text.strip():
            self.set_speaking(True)
            res = self.ai_brain.process(text.strip())
            self.set_speaking(False)
            if self.on_reply:
                self.on_reply(res.get("reply", ""))

    def _show_menu(self, pos: QPoint):
        menu = QMenu(self)
        if self.ai_brain:
            for p_name in self.ai_brain.PERSONALITIES:
                act = menu.addAction(f"Personality: {p_name}")
                act.setCheckable(True)
                act.setChecked(self.ai_brain.personality == p_name)
                act.triggered.connect(lambda checked=False, name=p_name: self.ai_brain.set_personality(name))
            menu.addSeparator()
        hide_act = menu.addAction("Hide Floating Orb")
        hide_act.triggered.connect(self.hide)
        menu.exec(pos)
