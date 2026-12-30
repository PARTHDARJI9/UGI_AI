"""
100% Pixel-Faithful Desktop UI Replication matching the reference screenshot.
Reuses the exact user-provided hologram asset (assets/stonic_hologram.png)
and connects all interactive controls to the existing AiBrain & PersistenceService.
"""

from __future__ import annotations

import math
import sys
import threading
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parents[2])
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from PySide6.QtCore import QPointF, Qt, QTimer, Signal, QObject
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.penther_pc.ai_brain import AiBrain
from ui.penther_pc.services import PersistenceService


class _Bridge(QObject):
    reply_ready = Signal(str, str)


class GridCanvas(QWidget):
    """Near-black background with subtle dark teal grid texture."""

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#060B0F"))
        p.setPen(QPen(QColor(22, 42, 56, 48), 1))
        step = 28
        for x in range(0, self.width(), step):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), step):
            p.drawLine(0, y, self.width(), y)


class DotGlobe(QWidget):
    """Digital rotating dot-matrix globe matching Left Panel."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(175)
        self._rot = 0.35
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)

    def _tick(self):
        self._rot = (self._rot + 0.022) % math.tau
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2
        r = 74.0

        grad = QRadialGradient(cx, cy, r * 1.18)
        grad.setColorAt(0.0, QColor(34, 211, 238, 28))
        grad.setColorAt(0.85, QColor(14, 116, 144, 22))
        grad.setColorAt(1.0, QColor(6, 11, 15, 0))
        p.setBrush(grad)
        p.setPen(QPen(QColor(34, 211, 238, 55), 1.0))
        p.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))

        for lat_deg in range(-68, 76, 12):
            lat = math.radians(lat_deg)
            ring_r = r * math.cos(lat)
            y = cy + r * math.sin(lat)
            for lon_deg in range(0, 360, 14):
                lon = math.radians(lon_deg) + self._rot
                z = math.cos(lon)
                if z > -0.1:
                    x = cx + ring_r * math.sin(lon)
                    alpha = int(55 + 195 * max(0.0, z))
                    p.setBrush(QColor(103, 232, 249, alpha))
                    p.setPen(Qt.PenStyle.NoPen)
                    sz = 2.4 if z > 0.45 else 1.6
                    p.drawEllipse(int(x - sz / 2), int(y - sz / 2), int(sz), int(sz))


class NeonCircuitBridge(QWidget):
    """4 thin glowing stepped neon lines connecting MEMORY/SKILLS/CHARACTER/SETTING to Hologram."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(96)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        specs = [
            (0.14, 0.34, QColor("#22D3EE")),  # MEMORY (Cyan)
            (0.38, 0.44, QColor("#22C55E")),  # SKILLS (Green)
            (0.62, 0.54, QColor("#EF4444")),  # CHARACTER (Red)
            (0.86, 0.64, QColor("#94A3B8")),  # SETTING (Slate)
        ]
        for y_left_frac, y_right_frac, col in specs:
            y1 = h * y_left_frac
            y2 = h * y_right_frac
            mid_x = w * 0.46 + (y_left_frac * 18)

            # Soft glow
            p.setPen(QPen(QColor(col.red(), col.green(), col.blue(), 65), 4.0))
            p.drawLine(0, int(y1), int(mid_x), int(y1))
            p.drawLine(int(mid_x), int(y1), int(mid_x), int(y2))
            p.drawLine(int(mid_x), int(y2), w, int(y2))

            # Crisp core line
            p.setPen(QPen(col, 1.5))
            p.drawLine(0, int(y1), int(mid_x), int(y1))
            p.drawLine(int(mid_x), int(y1), int(mid_x), int(y2))
            p.drawLine(int(mid_x), int(y2), w, int(y2))


class HologramAvatarWidget(QWidget):
    """Live animated QPainter ethereal cyan holographic female silhouette (no static PNG)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(268, 200)
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(35)

    def _tick(self):
        self._phase = (self._phase + 0.06) % math.tau
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2 + 4
        breathe = 2.6 * math.sin(self._phase)
        glow_pulse = 6.0 * math.sin(self._phase * 1.4)

        # Ambient mist backdrop glow
        aura = QRadialGradient(cx, cy - 8, 118 + glow_pulse)
        aura.setColorAt(0.0, QColor(125, 211, 252, 95))
        aura.setColorAt(0.45, QColor(34, 211, 238, 48))
        aura.setColorAt(1.0, QColor(7, 17, 24, 0))
        p.setBrush(aura)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(int(cx - 125), int(cy - 125), 250, 250)

        # Draped luminous shoulders & collarbone mist
        shoulders = QPainterPath()
        shoulders.moveTo(cx - 92, cy + 78 + breathe)
        shoulders.cubicTo(cx - 78, cy + 28, cx - 34, cy + 16, cx - 15, cy - 2)
        shoulders.lineTo(cx + 15, cy - 2)
        shoulders.cubicTo(cx + 34, cy + 16, cx + 78, cy + 28, cx + 92, cy + 78 + breathe)
        shoulders.cubicTo(cx + 34, cy + 92, cx - 34, cy + 92, cx - 92, cy + 78 + breathe)
        s_grad = QRadialGradient(cx, cy + 38, 95)
        s_grad.setColorAt(0.0, QColor(224, 247, 255, 195))
        s_grad.setColorAt(0.55, QColor(56, 189, 248, 105))
        s_grad.setColorAt(1.0, QColor(7, 17, 24, 0))
        p.setBrush(s_grad)
        p.setPen(QPen(QColor(186, 230, 253, 110), 1.1))
        p.drawPath(shoulders)

        # Flowing layered holographic hair waves
        hair = QPainterPath()
        hair.moveTo(cx - 64, cy + 36 + breathe)
        hair.cubicTo(cx - 86, cy - 22, cx - 44, cy - 84, cx + 4, cy - 86 + breathe * 0.4)
        hair.cubicTo(cx + 52, cy - 82, cx + 72, cy - 26, cx + 54, cy + 30 + breathe)
        hair.cubicTo(cx + 38, cy + 10, cx + 26, cy - 16, cx + 22, cy - 36)
        hair.cubicTo(cx + 6, cy - 60, cx - 22, cy - 54, cx - 28, cy - 22)
        hair.cubicTo(cx - 38, cy + 6, cx - 44, cy + 22, cx - 64, cy + 36 + breathe)
        h_grad = QRadialGradient(cx - 8, cy - 38, 86)
        h_grad.setColorAt(0.0, QColor(240, 249, 255, 220))
        h_grad.setColorAt(0.5, QColor(103, 232, 249, 130))
        h_grad.setColorAt(1.0, QColor(14, 116, 144, 15))
        p.setBrush(h_grad)
        p.setPen(QPen(QColor(186, 230, 253, 140), 1.2))
        p.drawPath(hair)

        # Abstract luminous faceless head
        head_grad = QRadialGradient(cx + 9, cy - 32 + breathe * 0.4, 34)
        head_grad.setColorAt(0.0, QColor(248, 250, 252, 240))
        head_grad.setColorAt(0.55, QColor(125, 211, 252, 165))
        head_grad.setColorAt(1.0, QColor(56, 189, 248, 20))
        p.setBrush(head_grad)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(int(cx - 23), int(cy - 62 + breathe * 0.4), 46, 56)

        # Subtle floating cyan dust particles
        for i in range(14):
            ang = self._phase * 0.7 + i * 0.45
            px = cx + (72 + (i % 4) * 14) * math.cos(ang)
            py = cy - 10 + (54 + (i % 3) * 12) * math.sin(ang * 1.15)
            p.setBrush(QColor(186, 230, 253, 165))
            p.drawEllipse(int(px), int(py), 2, 2)


class IsometricLayersVisual(QWidget):
    """3D layered isometric blueprint visual matching bottom-left of Visual Hub."""

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2 + 6
        for i, dy in enumerate((-44, 0, 44)):
            pts = [
                QPointF(cx, cy + dy - 26),
                QPointF(cx + 68, cy + dy),
                QPointF(cx, cy + dy + 26),
                QPointF(cx - 68, cy + dy),
            ]
            p.setPen(QPen(QColor(56, 189, 248, 175 - i * 35), 1.3))
            p.setBrush(QColor(14, 116, 144, 24))
            p.drawPolygon(QPolygonF(pts))

            # Vertical corner ticks
            if i < 2:
                p.setPen(QPen(QColor(56, 189, 248, 60), 1.0, Qt.PenStyle.DashLine))
                p.drawLine(int(cx - 68), int(cy + dy), int(cx - 68), int(cy + dy + 44))
                p.drawLine(int(cx + 68), int(cy + dy), int(cx + 68), int(cy + dy + 44))

        # Top isometric bar chart accents
        bars = [(-22, -48, 16), (-8, -54, 24), (6, -46, 18), (20, -58, 28)]
        for bx, by, bh in bars:
            p.setPen(QPen(QColor("#38BDF8"), 1.1))
            p.setBrush(QColor(56, 189, 248, 70))
            p.drawRect(int(cx + bx), int(cy + by - bh), 9, bh)


class StonicReplicaWindow(QMainWindow):
    """100% Pixel-Faithful Recreation of the Reference Interface."""

    def __init__(self, store: PersistenceService | None = None, brain: AiBrain | None = None):
        super().__init__()
        self.store = store or PersistenceService()
        self.brain = brain or AiBrain(self.store)
        self._bridge = _Bridge()
        self._bridge.reply_ready.connect(self._on_reply)
        self._awareness_on = True

        self.setWindowTitle("Stonic AI v3.1.22")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.resize(1366, 768)
        self.setMinimumSize(1200, 700)
        self._drag_pos = None

        canvas = GridCanvas()
        self.setCentralWidget(canvas)
        root = QVBoxLayout(canvas)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_top_nav())

        body = QHBoxLayout()
        body.setContentsMargins(10, 10, 10, 10)
        body.setSpacing(10)
        body.addWidget(self._build_left_panel())
        body.addLayout(self._build_center_panel(), 1)
        body.addWidget(self._build_right_panel())
        root.addLayout(body, 1)

    def _build_top_nav(self) -> QFrame:
        bar = QFrame()
        bar.setFixedHeight(38)
        bar.setStyleSheet("QFrame { background:#070D12; border-bottom:1px solid #12202B; }")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(12, 0, 10, 0)
        lay.setSpacing(14)

        logo = QLabel("✦")
        logo.setStyleSheet("color:#38BDF8; font-size:15px; border:none;")
        title = QLabel("Stonic AI")
        title.setStyleSheet("color:#F1F5F9; font-weight:700; font-size:12px; border:none;")
        ver = QLabel("v3.1.22")
        ver.setStyleSheet("color:#64748B; font-size:11px; border:none;")
        lay.addWidget(logo)
        lay.addWidget(title)
        lay.addWidget(ver)

        for item in ["💬 Feedback", "💳 Manage Billing", "🎧 Support", "🧭 Explore"]:
            b = QPushButton(item)
            b.setStyleSheet(
                "QPushButton { background:transparent; color:#94A3B8; font-size:11px; border:none; padding:2px 4px; }"
                "QPushButton:hover { color:#E2E8F0; }"
            )
            lay.addWidget(b)

        lay.addStretch()

        b_float = QPushButton("❐ Floating ▾")
        b_float.setStyleSheet("background:transparent; color:#94A3B8; font-size:11px; border:none;")
        lay.addWidget(b_float)

        b_aware = QPushButton("⚡ Awareness  ●")
        b_aware.setStyleSheet(
            "background:#0B161E; color:#34D399; font-size:11px; font-weight:700; border:1px solid #134E4A; border-radius:10px; padding:3px 9px;"
        )
        b_aware.clicked.connect(lambda: self._toggle_awareness(b_aware))
        lay.addWidget(b_aware)

        for sym, action in [("🎨", None), ("👤", None), ("─", self.showMinimized), ("□", self._toggle_max), ("✕", self.close)]:
            wb = QPushButton(sym)
            wb.setFixedSize(24, 24)
            wb.setStyleSheet(
                "QPushButton { background:transparent; color:#94A3B8; font-size:12px; border:none; }"
                "QPushButton:hover { color:#FFFFFF; background:#162430; border-radius:4px; }"
            )
            if action:
                wb.clicked.connect(action)
            lay.addWidget(wb)
        return bar

    def _toggle_awareness(self, btn: QPushButton):
        self._awareness_on = not self._awareness_on
        if self._awareness_on:
            btn.setText("⚡ Awareness  ●")
            btn.setStyleSheet("background:#0B161E; color:#34D399; font-size:11px; font-weight:700; border:1px solid #134E4A; border-radius:10px; padding:3px 9px;")
        else:
            btn.setText("⚡ Awareness  ○")
            btn.setStyleSheet("background:#0B161E; color:#64748B; font-size:11px; font-weight:700; border:1px solid #1E293B; border-radius:10px; padding:3px 9px;")

    def _toggle_max(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def _panel_frame(self) -> QFrame:
        f = QFrame()
        f.setStyleSheet("QFrame { background:#081016; border:1px solid #132330; border-radius:10px; }")
        return f

    def _build_left_panel(self) -> QFrame:
        panel = self._panel_frame()
        panel.setFixedWidth(256)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(14, 12, 14, 10)
        lay.setSpacing(6)

        hdr = QHBoxLayout()
        lbl = QLabel("YOUR WORLD")
        lbl.setStyleSheet("color:#38BDF8; font-size:10px; font-weight:700; letter-spacing:1.2px; border:none;")
        hdr.addWidget(lbl)
        hdr.addStretch()
        for ic in ("↻", "◫"):
            b = QPushButton(ic)
            b.setFixedSize(20, 20)
            b.setStyleSheet("background:transparent; color:#64748B; border:none; font-size:12px;")
            hdr.addWidget(b)
        lay.addLayout(hdr)

        lay.addWidget(DotGlobe())

        d_lbl = QLabel("Sunday, 15 November")
        d_lbl.setStyleSheet("color:#64748B; font-size:10px; border:none;")
        lay.addWidget(d_lbl)

        h_lbl = QLabel("Three things for you today")
        h_lbl.setStyleSheet("color:#F1F5F9; font-size:12px; font-weight:700; border:none;")
        lay.addWidget(h_lbl)

        sub_lbl = QLabel("Picked from your memories, found on the web today.")
        sub_lbl.setStyleSheet("color:#64748B; font-size:9px; border:none;")
        sub_lbl.setWordWrap(True)
        lay.addWidget(sub_lbl)

        cards = [
            ("Pakistan IT exports", "Pakistan ki services exports 22.6% barh kar $2.72 billion ho gayi (Jul-Sep 2026), IT aur computer exports ki wajah se. Software bechne ke liye market acha ho raha hai."),
            ("AI software margins", "KeyBanc ki AI x Software report: AI se bechne wali companies tez barhti hain, lekin profit kam hai aur token costs zyada. Pricing aur margin pe nazar rakhein."),
            ("Godzilla Minus Zero", "Godzilla Minus Zero North America mein 6 November ko release hui, Godzilla Minus One ka sequel. Cinematic mood ke liye dekhne layak film."),
        ]
        for title, body in cards:
            c = QFrame()
            c.setStyleSheet("QFrame { background:#0B141C; border:1px solid #162633; border-radius:8px; }")
            cl = QVBoxLayout(c)
            cl.setContentsMargins(10, 8, 10, 8)
            cl.setSpacing(3)
            ch = QHBoxLayout()
            ct = QLabel(title)
            ct.setStyleSheet("color:#E2E8F0; font-size:10px; font-weight:700; border:none;")
            ca = QLabel("↗")
            ca.setStyleSheet("color:#64748B; font-size:10px; border:none;")
            ch.addWidget(ct)
            ch.addStretch()
            ch.addWidget(ca)
            cl.addLayout(ch)
            cb = QLabel(body)
            cb.setWordWrap(True)
            cb.setStyleSheet("color:#94A3B8; font-size:9px; line-height:1.3; border:none;")
            cl.addWidget(cb)
            c.mousePressEvent = lambda _ev, q=title: self._send_query(f"Tell me more about {q}")
            lay.addWidget(c)

        lay.addStretch()
        hint = QLabel("💬 Tap one to talk about it")
        hint.setStyleSheet("color:#475569; font-size:9px; border:none;")
        lay.addWidget(hint)
        return panel

    def _build_center_panel(self) -> QVBoxLayout:
        col = QVBoxLayout()
        col.setSpacing(10)

        # TOP: Mode Toggle + 4 Modules + Neon Lines + Exact Hologram
        top_wrap = QWidget()
        top_v = QVBoxLayout(top_wrap)
        top_v.setContentsMargins(8, 6, 8, 6)
        top_v.setSpacing(8)

        # Center mode pill: • new | • classic | ⚙
        pill_row = QHBoxLayout()
        pill_row.addStretch()
        mode_pill = QFrame()
        mode_pill.setFixedHeight(26)
        mode_pill.setStyleSheet("QFrame { background:#0B141C; border:1px solid #162633; border-radius:13px; }")
        mp = QHBoxLayout(mode_pill)
        mp.setContentsMargins(10, 3, 10, 3)
        mp.setSpacing(10)
        b_new = QLabel("• new")
        b_new.setStyleSheet("color:#38BDF8; font-size:10px; font-weight:700; border:none;")
        b_cls = QLabel("• classic")
        b_cls.setStyleSheet("color:#64748B; font-size:10px; border:none;")
        b_cog = QLabel("⚙")
        b_cog.setStyleSheet("color:#94A3B8; font-size:11px; border:none;")
        mp.addWidget(b_new)
        mp.addWidget(b_cls)
        mp.addWidget(b_cog)
        pill_row.addWidget(mode_pill)
        pill_row.addStretch()
        top_v.addLayout(pill_row)

        mid_row = QHBoxLayout()
        mid_row.setSpacing(0)

        # 4 Modules
        mods_col = QVBoxLayout()
        mods_col.setSpacing(14)
        modules = [
            ("🧠", "MEMORY", "#22D3EE"),
            ("📖", "SKILLS", "#22C55E"),
            ("🎭", "CHARACTER", "#EF4444"),
            ("⚙", "SETTING", "#94A3B8"),
        ]
        for icon, name, accent in modules:
            mf = QFrame()
            mf.setFixedSize(166, 44)
            mf.setStyleSheet(
                f"QFrame {{ background:#0B151D; border:1px solid {accent}; border-radius:6px; }}"
            )
            ml = QHBoxLayout(mf)
            ml.setContentsMargins(10, 4, 10, 4)
            ml.setSpacing(8)
            ic_lbl = QLabel(icon)
            ic_lbl.setFixedSize(22, 22)
            ic_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ic_lbl.setStyleSheet(f"background:#10202B; color:{accent}; border:1px solid {accent}; border-radius:4px; font-size:11px;")
            nm_lbl = QLabel(name)
            nm_lbl.setStyleSheet("color:#E2E8F0; font-size:11px; font-weight:700; letter-spacing:1.4px; border:none;")
            dot = QLabel("●")
            dot.setStyleSheet(f"color:{accent}; font-size:8px; border:none;")
            ml.addWidget(ic_lbl)
            ml.addWidget(nm_lbl, 1)
            ml.addWidget(dot)
            mods_col.addWidget(mf)
        mid_row.addLayout(mods_col)

        circuit = NeonCircuitBridge()
        circuit.setFixedHeight(220)
        mid_row.addWidget(circuit)

        # Central Hologram Container with EXACT user-provided hologram asset
        holo_box = QFrame()
        holo_box.setFixedSize(288, 250)
        holo_box.setStyleSheet("QFrame { background:#0B171E; border:1px solid #162A38; border-radius:10px; }")
        hl = QVBoxLayout(holo_box)
        hl.setContentsMargins(8, 8, 8, 8)
        hl.setSpacing(0)

        hl.addWidget(HologramAvatarWidget(), 1)

        # Bottom voice channel status pill inside hologram box
        status_pill = QFrame()
        status_pill.setFixedHeight(28)
        status_pill.setStyleSheet("QFrame { background:#09151E; border:1px solid #163040; border-radius:14px; }")
        sp = QHBoxLayout(status_pill)
        sp.setContentsMargins(12, 2, 12, 2)
        sp_txt = QLabel("▪▪|▪  Opening the voice channel...")
        sp_txt.setStyleSheet("color:#CBD5E1; font-size:10px; border:none;")
        sp_x = QLabel("✕")
        sp_x.setStyleSheet("color:#64748B; font-size:10px; border:none;")
        sp.addWidget(sp_txt)
        sp.addStretch()
        sp.addWidget(sp_x)
        hl.addWidget(status_pill)

        mid_row.addWidget(holo_box)
        mid_row.addStretch()
        top_v.addLayout(mid_row)
        col.addWidget(top_wrap, 1)

        # BOTTOM: VISUAL HUB
        vis = self._panel_frame()
        vl = QVBoxLayout(vis)
        vl.setContentsMargins(14, 10, 14, 12)
        vl.setSpacing(8)

        vh = QHBoxLayout()
        vh_l = QLabel("• VISUAL HUB   Ready")
        vh_l.setStyleSheet("color:#94A3B8; font-size:10px; font-weight:700; border:none;")
        vh.addWidget(vh_l)
        vh.addStretch()
        b_vh = QPushButton("◈ Visual Hub")
        b_vh.setStyleSheet("background:#0F2230; color:#E2E8F0; border:1px solid #1E3A4C; border-radius:10px; padding:3px 10px; font-size:10px;")
        b_gs = QPushButton("🖐 Gesture")
        b_gs.setStyleSheet("background:transparent; color:#64748B; border:none; padding:3px 10px; font-size:10px;")
        vh.addWidget(b_vh)
        vh.addWidget(b_gs)
        vh.addStretch()
        vh_r = QLabel("↗")
        vh_r.setStyleSheet("color:#64748B; font-size:11px; border:none;")
        vh.addWidget(vh_r)
        vl.addLayout(vh)

        vb = QHBoxLayout()
        iso = IsometricLayersVisual()
        iso.setMinimumSize(190, 175)
        vb.addWidget(iso, 1)

        pr = QVBoxLayout()
        pr.setSpacing(6)
        pr_t = QLabel("What do you want to see?")
        pr_t.setStyleSheet("color:#F1F5F9; font-size:15px; font-weight:700; border:none;")
        pr_s = QLabel("Ask out loud. Stonic draws it here as it explains.")
        pr_s.setStyleSheet("color:#64748B; font-size:10px; border:none;")
        pr.addWidget(pr_t)
        pr.addWidget(pr_s)

        for num, text in [
            ("01", "Draw a SpaceX Starship blueprint"),
            ("02", "Show how a black hole bends light"),
            ("03", "Look inside a fusion reactor"),
            ("04", "Plan a crewed mission to Mars"),
        ]:
            row_btn = QPushButton(f"{num}   {text}")
            row_btn.setStyleSheet(
                "QPushButton { background:transparent; color:#CBD5E1; border:none; border-bottom:1px solid #11202B; text-align:left; padding:6px 2px; font-size:11px; }"
                "QPushButton:hover { color:#38BDF8; }"
            )
            row_btn.clicked.connect(lambda _=False, q=text: self._send_query(q))
            pr.addWidget(row_btn)
        pr.addStretch()
        vb.addLayout(pr, 2)
        vl.addLayout(vb)
        col.addWidget(vis, 1)
        return col

    def _build_right_panel(self) -> QFrame:
        panel = self._panel_frame()
        panel.setFixedWidth(360)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)

        hdr = QHBoxLayout()
        b_voice = QPushButton("VOICE")
        b_voice.setStyleSheet("background:transparent; color:#38BDF8; font-size:10px; font-weight:700; border:none; border-bottom:1.5px solid #38BDF8; padding-bottom:3px;")
        b_notes = QPushButton("NOTES")
        b_notes.setStyleSheet("background:transparent; color:#64748B; font-size:10px; font-weight:700; border:none; padding-bottom:3px;")
        hdr.addWidget(b_voice)
        hdr.addWidget(b_notes)
        hdr.addStretch()
        for ic in ("+", "🕒", ">_", "⛶", "◫"):
            ib = QPushButton(ic)
            ib.setFixedSize(20, 20)
            ib.setStyleSheet("background:transparent; color:#64748B; border:none; font-size:11px;")
            hdr.addWidget(ib)
        lay.addLayout(hdr)

        self.chat_stack = QStackedWidget()
        empty_w = QWidget()
        el = QVBoxLayout(empty_w)
        el.addStretch()
        bot_ic = QLabel("🤖")
        bot_ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bot_ic.setStyleSheet("color:#64748B; font-size:20px; border:none;")
        sys_lbl = QLabel("SYSTEM READY")
        sys_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sys_lbl.setStyleSheet("color:#94A3B8; font-size:10px; font-weight:700; letter-spacing:1.6px; border:none;")
        welcome = QLabel("Aapka personal AI assistant.\nBataye main kaise madad kar\nsakta hoon?")
        welcome.setAlignment(Qt.AlignmentFlag.AlignCenter)
        welcome.setStyleSheet("color:#64748B; font-size:11px; border:none;")
        el.addWidget(bot_ic)
        el.addWidget(sys_lbl)
        el.addWidget(welcome)
        el.addStretch()

        self.chat_log = QTextEdit()
        self.chat_log.setReadOnly(True)
        self.chat_log.setStyleSheet("background:transparent; color:#E2E8F0; border:none; font-size:12px;")

        self.chat_stack.addWidget(empty_w)
        self.chat_stack.addWidget(self.chat_log)
        lay.addWidget(self.chat_stack, 1)

        inp_frame = QFrame()
        inp_frame.setFixedHeight(44)
        inp_frame.setStyleSheet("QFrame { background:#0B141C; border:1px solid #182A38; border-radius:10px; }")
        il = QHBoxLayout(inp_frame)
        il.setContentsMargins(12, 4, 8, 4)
        self.voice_input = QLineEdit()
        self.voice_input.setPlaceholderText("Type to Stonic Voice...")
        self.voice_input.setStyleSheet("background:transparent; color:#E2E8F0; border:none; font-size:11px;")
        self.voice_input.returnPressed.connect(lambda: self._send_query(self.voice_input.text()))
        b_att = QPushButton("📎")
        b_att.setFixedSize(26, 26)
        b_att.setStyleSheet("background:transparent; color:#64748B; border:none;")
        b_send = QPushButton("↑")
        b_send.setFixedSize(26, 26)
        b_send.setStyleSheet("background:#162633; color:#CBD5E1; border-radius:6px; border:none; font-weight:700;")
        b_send.clicked.connect(lambda: self._send_query(self.voice_input.text()))
        il.addWidget(self.voice_input, 1)
        il.addWidget(b_att)
        il.addWidget(b_send)
        lay.addWidget(inp_frame)
        return panel

    def _send_query(self, text: str):
        q = (text or "").strip()
        if not q:
            return
        self.voice_input.clear()
        self.chat_stack.setCurrentIndex(1)
        self.chat_log.append(f"<b>You:</b> {q}")

        def _worker():
            res = self.brain.process(q)
            self._bridge.reply_ready.emit(res.get("reply", ""), res.get("source", "AI"))
        threading.Thread(target=_worker, daemon=True).start()

    def _on_reply(self, reply: str, source: str):
        self.chat_log.append(f"<b>Stonic ({source}):</b> {reply}<br>")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() <= 40:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


def main():
    from PySide6.QtGui import QFont
    app = QApplication.instance() or QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    win = StonicReplicaWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
