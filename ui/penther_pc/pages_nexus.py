"""
PENTHER PC — Command Nexus Page (100% Original PENTHER/UGI Design)
3-Column Futuristic Command Center:
- Left: Rotating Dot-Matrix Globe + "Three things for you today" (Live Web + Memory)
- Center Top: Neural Core Hub (Memory / Skills / Personality / Settings -> Holographic Core)
- Center Bottom: Visual Hub & Gesture Control (Isometric Blueprint + Interactive Prompts)
- Right: Voice & Chat + Quick Notes (Powered by AiBrain + Ollama + VoiceService)
"""

from __future__ import annotations

import math
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl, Signal, QObject
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.penther_pc.particle_orb import ParticleOrbOverlay


class _NexusSignals(QObject):
    feed_ready = Signal(list)
    ai_reply = Signal(str, str)
    voice_text = Signal(str)
    holo_state = Signal(str)
    holo_level = Signal(float)


class DotGlobeWidget(QWidget):
    """Original QPainter rotating dot-matrix globe widget."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(175)
        self._rot = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(45)

    def _tick(self):
        self._rot = (self._rot + 0.03) % math.tau
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2
        r = min(self.width(), self.height()) * 0.42

        grad = QRadialGradient(cx, cy, r * 1.25)
        grad.setColorAt(0.0, QColor(56, 189, 248, 35))
        grad.setColorAt(1.0, QColor(11, 15, 23, 0))
        p.setBrush(grad)
        p.setPen(QPen(QColor(56, 189, 248, 70), 1.2))
        p.drawEllipse(int(cx - r), int(cy - r), int(r * 2), int(r * 2))

        for lat_deg in range(-60, 75, 15):
            lat = math.radians(lat_deg)
            ring_r = r * math.cos(lat)
            y = cy + r * math.sin(lat)
            for lon_deg in range(0, 360, 18):
                lon = math.radians(lon_deg) + self._rot
                z = math.cos(lon)
                if z > -0.15:
                    x = cx + ring_r * math.sin(lon)
                    alpha = int(80 + 175 * max(0.0, z))
                    p.setBrush(QColor(56, 189, 248, alpha))
                    p.setPen(Qt.PenStyle.NoPen)
                    sz = 2.6 if z > 0.5 else 1.8
                    p.drawEllipse(int(x - sz / 2), int(y - sz / 2), int(sz), int(sz))


class _CircuitTracesWidget(QWidget):
    """Draws the 4 glowing connection lines from MEMORY/SKILLS/CHARACTER/SETTING to the hologram's left edge."""

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        colors = [
            QColor(56, 189, 248, 190),
            QColor(16, 185, 129, 190),
            QColor(244, 63, 94, 190),
            QColor(148, 163, 184, 170),
        ]
        for i, col in enumerate(colors):
            sy = h * (0.14 + i * 0.24)
            ey = h * (0.28 + i * 0.14)
            mid_x = w * (0.38 + (i % 2) * 0.16)
            p.setPen(QPen(col, 1.6))
            p.drawLine(0, int(sy), int(mid_x), int(sy))
            p.drawLine(int(mid_x), int(sy), int(mid_x), int(ey))
            p.drawLine(int(mid_x), int(ey), w, int(ey))


class NeuralCoreWidget(QWidget):
    """Neural Core right-hand container: 4 circuit lines connecting to transparent WebGL QWebEngineView."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(230)
        self._ready = False
        self._pending_state = "idle"

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self._traces = _CircuitTracesWidget()
        self._traces.setMinimumWidth(64)
        lay.addWidget(self._traces, 1)

        self.holo_view = QWebEngineView(self)
        self.holo_view.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.holo_view.setStyleSheet("background: transparent;")
        self.holo_view.page().setBackgroundColor(Qt.GlobalColor.transparent)
        self.holo_view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.holo_view.setMinimumSize(180, 228)
        self.holo_view.setMaximumSize(340, 420)
        self.holo_view.loadFinished.connect(self._on_loaded)

        holo_path = Path(__file__).resolve().parents[2] / "penther_hologram.html"
        self.holo_view.load(QUrl.fromLocalFile(str(holo_path)))
        lay.addWidget(self.holo_view, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Scale hologram cleanly (~300x380 at 1920x1043 window size)
        target_h = max(228, min(380, self.height() - 4))
        target_w = int(target_h * (300.0 / 380.0))
        self.holo_view.setFixedSize(target_w, target_h)

    def _on_loaded(self, ok: bool):
        self._ready = ok
        if ok:
            self.set_state(self._pending_state)

    def set_state(self, state: str):
        self._pending_state = state
        if self._ready:
            self.holo_view.page().runJavaScript(
                f"if(window.holo) window.holo.setState({state!r});"
            )

    def set_level(self, level: float):
        if self._ready:
            val = max(0.0, min(1.0, float(level)))
            self.holo_view.page().runJavaScript(
                f"if(window.holo) window.holo.setLevel({val:.3f});"
            )

    def set_active(self, active: bool):
        self.set_state("thinking" if active else "idle")


class IsometricVisualWidget(QWidget):
    """Original QPainter isometric layered blueprint visual."""

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2
        for layer, dy in enumerate((-32, 0, 32)):
            pts = [
                (cx, cy + dy - 22),
                (cx + 58, cy + dy),
                (cx, cy + dy + 22),
                (cx - 58, cy + dy),
            ]
            p.setPen(QPen(QColor(56, 189, 248, 190 - layer * 35), 1.5))
            p.setBrush(QColor(56, 189, 248, 22))
            from PySide6.QtCore import QPointF
            from PySide6.QtGui import QPolygonF
            p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))


class PentherNexusPage(QWidget):
    """Original 3-column PENTHER Command Nexus workspace."""

    navigate_requested = Signal(int)

    def __init__(self, store, brain, voice, gesture_engine, parent=None):
        super().__init__(parent)
        self.store = store
        self.brain = brain
        self.voice = voice
        self.gesture_engine = gesture_engine
        self._orb: ParticleOrbOverlay | None = None
        self._sig = _NexusSignals()
        self._sig.feed_ready.connect(self._render_feed)
        self._sig.ai_reply.connect(self._on_ai_reply)
        self._sig.voice_text.connect(self._submit_text)
        self._sig.holo_state.connect(self._set_holo_state)
        self._sig.holo_level.connect(self._set_holo_level)

        self._build_ui()
        QTimer.singleShot(400, self.refresh_world_feed)

    def apply_theme(self):
        """Called by PentherPcWindow._apply_theme_all() when theme changes."""
        pass

    def _card(self) -> QFrame:
        f = QFrame()
        f.setStyleSheet(
            "QFrame { background:#0F172A; border:1px solid #1E293B; border-radius:14px; }"
        )
        return f

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(12)

        # ---------------- LEFT COLUMN: YOUR WORLD ----------------
        left_card = self._card()
        left_card.setFixedWidth(290)
        left = QVBoxLayout(left_card)
        left.setContentsMargins(14, 14, 14, 14)
        left.setSpacing(8)

        hdr_l = QHBoxLayout()
        lbl_world = QLabel("PENTHER WORLD")
        lbl_world.setStyleSheet("color:#38BDF8; font-weight:800; font-size:12px; letter-spacing:1px; border:none;")
        btn_ref = QPushButton("↻")
        btn_ref.setFixedSize(28, 28)
        btn_ref.setStyleSheet("background:#1E293B; color:#E2E8F0; border-radius:8px; border:none;")
        btn_ref.clicked.connect(self.refresh_world_feed)
        hdr_l.addWidget(lbl_world)
        hdr_l.addStretch()
        hdr_l.addWidget(btn_ref)
        left.addLayout(hdr_l)

        left.addWidget(DotGlobeWidget())
        date_lbl = QLabel(datetime.now().strftime("%A, %d %B %Y"))
        date_lbl.setStyleSheet("color:#94A3B8; font-size:11px; border:none;")
        left.addWidget(date_lbl)

        title_3 = QLabel("Three things for you today")
        title_3.setStyleSheet("color:#F8FAFC; font-weight:700; font-size:14px; border:none;")
        left.addWidget(title_3)

        self.feed_list = QListWidget()
        self.feed_list.setStyleSheet(
            "QListWidget { background:transparent; border:none; color:#CBD5E1; font-size:12px; }"
            "QListWidget::item { background:#161E2E; border:1px solid #243044; border-radius:10px; padding:10px; margin-bottom:6px; }"
            "QListWidget::item:selected { border-color:#38BDF8; color:#FFFFFF; }"
        )
        self.feed_list.setWordWrap(True)
        self.feed_list.itemClicked.connect(lambda it: self._submit_text(f"આ વિષય પર ગુજરાતીમાં માહિતી આપો: {it.text()}"))
        left.addWidget(self.feed_list, 1)
        root.addWidget(left_card)

        # ---------------- CENTER COLUMN: NEURAL CORE + VISUAL HUB ----------------
        center = QVBoxLayout()
        center.setSpacing(12)

        core_card = self._card()
        core_lay = QVBoxLayout(core_card)
        core_lay.setContentsMargins(14, 12, 14, 12)

        top_bar = QHBoxLayout()
        lbl_core = QLabel("NEURAL CORE")
        lbl_core.setStyleSheet("color:#38BDF8; font-weight:800; font-size:12px; border:none;")
        self.btn_orb = QPushButton("✨ Floating Orb")
        self.btn_orb.setStyleSheet("background:#1E293B; color:#38BDF8; padding:5px 10px; border-radius:8px; border:1px solid #334155;")
        self.btn_orb.clicked.connect(self._toggle_orb)
        self.lbl_persona = QPushButton(f"🎭 {self.brain.personality}")
        self.lbl_persona.setStyleSheet("background:#1E293B; color:#F8FAFC; padding:5px 10px; border-radius:8px; border:1px solid #334155;")
        self.lbl_persona.clicked.connect(self._cycle_personality)
        top_bar.addWidget(lbl_core)
        top_bar.addStretch()
        top_bar.addWidget(self.lbl_persona)
        top_bar.addWidget(self.btn_orb)
        core_lay.addLayout(top_bar)

        mid = QHBoxLayout()
        nodes = QVBoxLayout()
        nodes.setSpacing(10)
        for label, target_idx in [("🧠 MEMORY", 8), ("⚡ SKILLS", 6), ("🎭 CHARACTER", -1), ("⚙ SETTING", 14)]:
            b = QPushButton(label)
            b.setStyleSheet(
                "QPushButton { background:#161E2E; color:#E2E8F0; border:1px solid #243044; border-radius:10px; padding:8px 12px; text-align:left; font-weight:700; }"
                "QPushButton:hover { border-color:#38BDF8; color:#38BDF8; }"
            )
            if target_idx >= 0:
                b.clicked.connect(lambda _=False, idx=target_idx: self.navigate_requested.emit(idx))
            else:
                b.clicked.connect(self._cycle_personality)
            nodes.addWidget(b)
        mid.addLayout(nodes)

        self.neural_core = NeuralCoreWidget()
        mid.addWidget(self.neural_core, 1)
        core_lay.addLayout(mid)
        center.addWidget(core_card, 1)

        # VISUAL HUB + GESTURE
        vis_card = self._card()
        vis_lay = QVBoxLayout(vis_card)
        vis_lay.setContentsMargins(14, 12, 14, 12)
        vis_hdr = QHBoxLayout()
        b_vis = QPushButton("◈ Visual Hub")
        b_ges = QPushButton("🖐 Gesture")
        for b in (b_vis, b_ges):
            b.setStyleSheet("background:#1E293B; color:#E2E8F0; padding:5px 12px; border-radius:8px; border:none;")
        vis_hdr.addWidget(b_vis)
        vis_hdr.addWidget(b_ges)
        vis_hdr.addStretch()
        vis_lay.addLayout(vis_hdr)

        vis_body = QHBoxLayout()
        vis_body.addWidget(IsometricVisualWidget(), 1)
        prompts = QVBoxLayout()
        p_title = QLabel("What do you want to see?")
        p_title.setStyleSheet("color:#F8FAFC; font-weight:700; font-size:15px; border:none;")
        prompts.addWidget(p_title)
        for num, text in [
            ("01", "Explain how AI & LLM agents work"),
            ("02", "Show today's top tech & India news"),
            ("03", "Explain my PC performance & health"),
            ("04", "Plan my productive day step by step"),
        ]:
            pb = QPushButton(f"{num}  {text}")
            pb.setStyleSheet(
                "QPushButton { background:#161E2E; color:#CBD5E1; border:1px solid #243044; border-radius:8px; padding:7px 10px; text-align:left; }"
                "QPushButton:hover { border-color:#38BDF8; color:#FFFFFF; }"
            )
            pb.clicked.connect(lambda _=False, q=text: self._submit_text(q))
            prompts.addWidget(pb)
        vis_body.addLayout(prompts, 2)
        vis_lay.addLayout(vis_body)
        b_ges.clicked.connect(lambda: self.navigate_requested.emit(3))
        center.addWidget(vis_card, 1)
        root.addLayout(center, 2)

        # ---------------- RIGHT COLUMN: VOICE & NOTES ----------------
        right_card = self._card()
        right_card.setFixedWidth(330)
        right = QVBoxLayout(right_card)
        right.setContentsMargins(14, 14, 14, 14)

        tabs = QHBoxLayout()
        btn_v = QPushButton("VOICE")
        btn_n = QPushButton("NOTES")
        for b in (btn_v, btn_n):
            b.setStyleSheet("background:#1E293B; color:#38BDF8; font-weight:800; padding:6px 14px; border-radius:8px; border:none;")
        tabs.addWidget(btn_v)
        tabs.addWidget(btn_n)
        tabs.addStretch()
        right.addLayout(tabs)

        self.right_stack = QStackedWidget()
        # Voice Chat page
        v_page = QWidget()
        vl = QVBoxLayout(v_page)
        vl.setContentsMargins(0, 6, 0, 0)
        self.chat_view = QTextEdit()
        self.chat_view.setReadOnly(True)
        self.chat_view.setStyleSheet("background:#0B0F17; color:#E2E8F0; border:1px solid #1E293B; border-radius:10px; padding:8px; font-size:13px;")
        self.chat_view.setPlainText("SYSTEM READY — બોલો Parth! ગમે તે પૂછો, હું તૈયાર છું.")
        vl.addWidget(self.chat_view, 1)

        in_row = QHBoxLayout()
        self.btn_mic = QPushButton("🎙")
        self.btn_mic.setFixedSize(36, 36)
        self.btn_mic.setStyleSheet("background:#1E293B; color:#38BDF8; border-radius:10px; border:1px solid #334155;")
        self.btn_mic.clicked.connect(self._listen_voice)
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("Ask PENTHER anything...")
        self.input_box.setStyleSheet("background:#111827; color:#F8FAFC; border:1px solid #243044; border-radius:10px; padding:8px;")
        self.input_box.returnPressed.connect(lambda: self._submit_text(self.input_box.text()))
        btn_send = QPushButton("↑")
        btn_send.setFixedSize(36, 36)
        btn_send.setStyleSheet("background:#2563EB; color:#FFFFFF; border-radius:10px; border:none; font-weight:800;")
        btn_send.clicked.connect(lambda: self._submit_text(self.input_box.text()))
        in_row.addWidget(self.btn_mic)
        in_row.addWidget(self.input_box, 1)
        in_row.addWidget(btn_send)
        vl.addLayout(in_row)

        # Notes page
        n_page = QWidget()
        nl = QVBoxLayout(n_page)
        nl.setContentsMargins(0, 6, 0, 0)
        self.notes_list = QListWidget()
        self.notes_list.setStyleSheet("background:#0B0F17; color:#E2E8F0; border:1px solid #1E293B; border-radius:10px; padding:6px;")
        nl.addWidget(self.notes_list, 1)
        self._refresh_notes()

        self.right_stack.addWidget(v_page)
        self.right_stack.addWidget(n_page)
        btn_v.clicked.connect(lambda: self.right_stack.setCurrentIndex(0))
        btn_n.clicked.connect(lambda: (self._refresh_notes(), self.right_stack.setCurrentIndex(1)))
        right.addWidget(self.right_stack, 1)
        root.addWidget(right_card)

    def _cycle_personality(self):
        names = list(self.brain.PERSONALITIES.keys())
        idx = (names.index(self.brain.personality) + 1) % len(names) if self.brain.personality in names else 0
        new_p = names[idx]
        self.brain.set_personality(new_p)
        self.lbl_persona.setText(f"🎭 {new_p}")

    def _toggle_orb(self):
        if self._orb is None:
            self._orb = ParticleOrbOverlay(self.brain, on_reply=lambda r: self.chat_view.append(f"\nPENTHER: {r}"))
        if self._orb.isVisible():
            self._orb.hide()
        else:
            self._orb.show()

    def _refresh_notes(self):
        self.notes_list.clear()
        for fact in self.store.state.get("learned_facts", []):
            self.notes_list.addItem(f"🧠 {fact}")
        for t in self.store.state.get("tasks", []):
            self.notes_list.addItem(f"✅ {t}")

    def refresh_world_feed(self):
        def _worker():
            raw = self.brain._live_web_search("India tech AI news today")
            lines = [ln.lstrip("- ").strip() for ln in raw.splitlines() if ln.strip()][:3]
            if not lines:
                lines = [
                    "Ollama Local AI (qwen2.5:1.5b) is ready on your PC.",
                    "Ask PENTHER any question in Gujarati, Hindi, or English.",
                    "Use Personality Modes or Floating Particle Orb anytime.",
                ]
            self._sig.feed_ready.emit(lines)
        threading.Thread(target=_worker, daemon=True).start()

    def _render_feed(self, items: list):
        self.feed_list.clear()
        for item in items:
            self.feed_list.addItem(item)

    def _set_holo_state(self, state: str):
        if hasattr(self, "neural_core"):
            self.neural_core.set_state(state)

    def _set_holo_level(self, level: float):
        if hasattr(self, "neural_core"):
            self.neural_core.set_level(level)

    def _listen_voice(self):
        self._sig.holo_state.emit("listening")
        stop_ev = threading.Event()

        def _mic_meter():
            try:
                import numpy as np
                import sounddevice as sd

                def _cb(indata, frames, time_info, status):
                    if stop_ev.is_set():
                        return
                    rms = float(np.sqrt(np.mean(indata ** 2)))
                    self._sig.holo_level.emit(min(1.0, rms * 8.0))

                with sd.InputStream(channels=1, samplerate=16000, blocksize=512, callback=_cb):
                    while not stop_ev.is_set():
                        stop_ev.wait(0.05)
            except Exception:
                pass

        threading.Thread(target=_mic_meter, daemon=True).start()

        if self.voice and hasattr(self.voice, "listen_once"):
            lang = self.store.state.get("language", "Gujarati-English Mix")

            def _on_done(ok: bool, txt: str):
                stop_ev.set()
                self._sig.holo_level.emit(0.0)
                if ok and txt:
                    self._sig.voice_text.emit(txt)
                else:
                    self._sig.holo_state.emit("idle")
                    self._sig.ai_reply.emit(txt or "માઇકમાંથી અવાજ સંભળાયો નહીં — ફરી બોલો અથવા નીચે લખો.", "Voice")

            self.voice.listen_once(lang, _on_done)
        else:
            stop_ev.set()
            self._sig.holo_state.emit("idle")

    def _submit_text(self, text: str):
        clean = (text or "").strip()
        if not clean:
            return
        self.input_box.clear()
        self.chat_view.append(f"\nParth: {clean}")
        self._sig.holo_state.emit("thinking")

        def _worker():
            res = self.brain.process(clean)
            self._sig.ai_reply.emit(res.get("reply", ""), res.get("source", "AI"))
        threading.Thread(target=_worker, daemon=True).start()

    def _on_ai_reply(self, reply: str, source: str):
        self.chat_view.append(f"PENTHER ({source}): {reply}")
        if self.voice and getattr(self.voice, "tts_enabled", False) and reply:
            def _speak_worker():
                self._sig.holo_state.emit("speaking")
                try:
                    import sys
                    if sys.platform == "win32":
                        import win32com.client
                        speed = float(self.store.state.get("voice_speed", 1.0))
                        sp = win32com.client.Dispatch("SAPI.SpVoice")
                        sp.Rate = max(-4, min(4, int((speed - 1.0) * 4)))
                        sp.Speak(reply[:240])
                except Exception:
                    pass
                finally:
                    self._sig.holo_state.emit("idle")
            threading.Thread(target=_speak_worker, daemon=True).start()
        else:
            self._sig.holo_state.emit("idle")
