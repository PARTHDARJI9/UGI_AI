"""
PENTHER PC — Redesigned Pages (Part 1)
1. DashboardPage (Clean, spacious mobile-inspired AI home + Chat + Stats + Quick Controls)
2. VoiceAiPage (Neural Voice AI + Modern Chat Bubbles + Waveform + Language/Model)
3. VisionPage (Vision Center: Camera, Screenshot Analysis, Screen Understanding)
4. GesturePage (Gesture Control Center)
5. HybridControlPage (Voice + Gesture Hybrid Control Dashboard)
6. AutomationPage (Automation Center with Approval-Based Safe Workflows)
7. AgentsPage (8-Agent Specialist Center)
"""

import os
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from ui.penther_pc.ai_brain import AiBrain
from ui.penther_pc.components import (
    AIChatPanel,
    DashboardCard,
    EmptyState,
    PageContainer,
    StatCard,
    ThemeManager,
)
from ui.penther_pc.gesture_engine import GestureEngine
from ui.penther_pc.services import (
    PersistenceService,
    SpecialistAgentsService,
    VoiceService,
    WindowsControlService,
)
from ui.penther_pc.theme import HolographicOrbWidget


# ==============================================================================
# 1. PREMIUM DASHBOARD
# ==============================================================================

class DashboardPage(PageContainer):
    navigate_requested = Signal(int)
    command_submitted = Signal(str)

    def __init__(self, store: PersistenceService, parent=None):
        super().__init__(
            "Welcome back, Parth",
            "Your intelligent Windows AI companion — ready to assist, automate, and monitor.",
            parent,
        )
        self.store = store

        # Hero AI Assistant Panel
        hero = DashboardCard(padding=18)
        hl = QHBoxLayout()
        hl.setSpacing(18)

        self.orb = HolographicOrbWidget(84)
        hl.addWidget(self.orb)

        col = QVBoxLayout()
        col.setSpacing(6)
        self.lbl_greet = QLabel(self._greeting_text())
        self.lbl_greet.setStyleSheet("font-size: 16px; font-weight: 700;")
        col.addWidget(self.lbl_greet)

        self.lbl_sub = QLabel("AI Brain Online  •  Voice Ready  •  IP Protected")
        self.lbl_sub.setStyleSheet(f"color: {ThemeManager.tokens()['text_muted']}; font-size: 12.5px;")
        col.addWidget(self.lbl_sub)

        row = QHBoxLayout()
        self.in_cmd = QLineEdit()
        self.in_cmd.setPlaceholderText("Ask PENTHER anything (e.g. Open WhatsApp, Search Google, Explain screen)...")
        self.in_cmd.returnPressed.connect(self._send)
        row.addWidget(self.in_cmd, 1)

        b_go = QPushButton("Ask AI")
        b_go.setProperty("variant", "primary")
        b_go.clicked.connect(self._send)
        row.addWidget(b_go)

        b_voice = QPushButton("🎙 Voice")
        b_voice.clicked.connect(lambda: self.navigate_requested.emit(1))
        row.addWidget(b_voice)

        b_gest = QPushButton("🖐 Gesture")
        b_gest.clicked.connect(lambda: self.navigate_requested.emit(3))
        row.addWidget(b_gest)
        col.addLayout(row)

        hl.addLayout(col, 1)
        hero.body.addLayout(hl)
        self.content.addWidget(hero)

        # System Monitoring Row
        stats_row = QHBoxLayout()
        stats_row.setSpacing(12)
        self.c_cpu = StatCard("CPU Usage", "--%", "primary")
        self.c_ram = StatCard("Memory (RAM)", "--%", "success")
        self.c_gpu = StatCard("GPU Status", "Checking...", "secondary")
        self.c_bat = StatCard("Power / Battery", "--", "warning")
        for c in (self.c_cpu, self.c_ram, self.c_gpu, self.c_bat):
            stats_row.addWidget(c, 1)
        self.content.addLayout(stats_row)

        # Quick PC Controls Card
        qc = DashboardCard(padding=14)
        qc.body.addWidget(QLabel("Quick PC Controls"))
        q_grid = QGridLayout()
        q_grid.setSpacing(8)
        ctrls = [
            ("💬 Open WhatsApp", lambda: self.command_submitted.emit("open whatsapp")),
            ("🌐 Open Chrome", lambda: self.command_submitted.emit("open chrome")),
            ("📸 Take Screenshot", lambda: self.command_submitted.emit("take screenshot")),
            ("👁 Explain Screen", lambda: self.command_submitted.emit("what is happening on my screen")),
            ("🔊 Volume Up", lambda: WindowsControlService.send_media_key(0xAF)),
            ("🔇 Mute Audio", lambda: WindowsControlService.send_media_key(0xAD)),
        ]
        for i, (lbl, fn) in enumerate(ctrls):
            b = QPushButton(lbl)
            b.clicked.connect(fn)
            q_grid.addWidget(b, i // 3, i % 3)
        qc.body.addLayout(q_grid)
        self.content.addWidget(qc)

        # Bottom Split: Recent Activities + Upcoming Tasks
        split = QHBoxLayout()
        split.setSpacing(12)

        act_card = DashboardCard(padding=14)
        act_card.body.addWidget(QLabel("Recent AI Activities"))
        self.act_list = QListWidget()
        self.act_list.setMaximumHeight(160)
        act_card.body.addWidget(self.act_list)
        split.addWidget(act_card, 1)

        task_card = DashboardCard(padding=14)
        task_card.body.addWidget(QLabel("Upcoming Tasks"))
        self.task_list = QListWidget()
        self.task_list.setMaximumHeight(160)
        task_card.body.addWidget(self.task_list)
        split.addWidget(task_card, 1)
        self.content.addLayout(split)
        self.content.addStretch()

        self.refresh_lists()

    @staticmethod
    def _greeting_text() -> str:
        hr = datetime.now().hour
        part = "Good Morning" if hr < 12 else ("Good Afternoon" if hr < 17 else "Good Evening")
        return f"{part}, Parth — How can I help you today?"

    def _send(self):
        t = self.in_cmd.text().strip()
        if t:
            self.in_cmd.clear()
            self.command_submitted.emit(t)

    def update_telemetry(self, snap: dict, gpu_str: str):
        self.c_cpu.set_value(f"{snap['cpu']}%", f"{snap['cores']} logical cores")
        self.c_ram.set_value(f"{snap['ram_pct']}%", f"{snap['ram_used_gb']:.1f} / {snap['ram_total_gb']:.0f} GB")
        self.c_gpu.set_value(gpu_str.split("(")[0].strip(), gpu_str)
        bat = snap["battery_pct"]
        if bat is not None:
            self.c_bat.set_value(f"{bat}%", "Charging" if snap["battery_charging"] else "On Battery")
        else:
            self.c_bat.set_value("AC Power", "Desktop Mode")

    def refresh_lists(self):
        self.act_list.clear()
        acts = self.store.state.get("recent_activities", [])
        if not acts:
            self.act_list.addItem("No recent AI activities yet.")
        else:
            for a in acts[:6]:
                self.act_list.addItem(a)

        self.task_list.clear()
        tasks = [t for t in self.store.state.get("tasks", []) if not t.get("done")]
        if not tasks:
            self.task_list.addItem("All caught up — no pending tasks.")
        else:
            for t in tasks[:6]:
                self.task_list.addItem(f"○ [{t.get('priority','MEDIUM')}] {t.get('title','')}")


# ==============================================================================
# 2. NEURAL VOICE AI & CHAT WORKSPACE
# ==============================================================================

class VoiceAiPage(PageContainer):
    brain_action = Signal(str)
    command_done = Signal()

    def __init__(self, store: PersistenceService, voice: VoiceService, brain: AiBrain, parent=None):
        super().__init__(
            "Neural Voice & AI Assistant",
            "Natural Gujarati, English & Hinglish conversation with voice, context memory & planning.",
            parent,
        )
        self.store = store
        self.voice = voice
        self.brain = brain

        # Controls Bar
        ctrl = DashboardCard(padding=12)
        row = QHBoxLayout()
        self.lbl_status = QLabel("● Ready")
        self.lbl_status.setStyleSheet(f"color: {ThemeManager.tokens()['success']}; font-weight: 600;")
        row.addWidget(self.lbl_status)

        self.wave = QProgressBar()
        self.wave.setRange(0, 100)
        self.wave.setValue(10)
        self.wave.setFixedWidth(130)
        self.wave.setTextVisible(False)
        row.addWidget(self.wave)
        row.addStretch()

        self.model_box = QComboBox()
        self.model_box.addItems(AiBrain.MODELS)
        self.model_box.setCurrentText(self.brain.selected_model)
        self.model_box.currentTextChanged.connect(self.brain.set_model)
        row.addWidget(QLabel("Model:"))
        row.addWidget(self.model_box)

        self.lang_box = QComboBox()
        self.lang_box.addItems(["Gujarati-English Mix", "Gujarati", "English", "Hindi"])
        self.lang_box.setCurrentText(self.store.state.get("language", "Gujarati-English Mix"))
        self.lang_box.currentTextChanged.connect(self._save_lang)
        row.addWidget(self.lang_box)

        self.chk_cont = QCheckBox("Continuous")
        row.addWidget(self.chk_cont)

        self.chk_speak = QCheckBox("Speak")
        self.chk_speak.toggled.connect(lambda on: setattr(self.voice, "tts_enabled", on))
        row.addWidget(self.chk_speak)
        ctrl.body.addLayout(row)
        self.content.addWidget(ctrl)

        self.chat = AIChatPanel()
        self.chat.setMinimumHeight(420)
        self.chat.message_submitted.connect(self.process_command)
        self.chat.mic_clicked.connect(self.start_mic)
        self.chat.add_message(
            "PENTHER AI",
            "નમસ્તે Parth! હું PENTHER છું. તમે 'Open WhatsApp', 'Open Chrome and search ...', 'Take Screenshot', 'Start gesture control', કે 'What is happening on my screen?' પૂછી શકો છો.",
            is_user=False,
        )
        self.content.addWidget(self.chat, 1)

        self._wave_timer = QTimer(self)
        self._wave_timer.timeout.connect(self._tick_wave)
        self._wv = 15

    def _save_lang(self, l: str):
        self.store.state["language"] = l
        self.store.save()

    def _tick_wave(self):
        self._wv = (self._wv + 24) % 100
        self.wave.setValue(max(15, self._wv))

    def start_mic(self):
        self.lbl_status.setText("● Listening...")
        self.lbl_status.setStyleSheet(f"color: {ThemeManager.tokens()['error']}; font-weight: 600;")
        self._wave_timer.start(80)
        self.voice.listen_once(self.lang_box.currentText(), self._on_mic_done)

    def _on_mic_done(self, ok: bool, txt: str):
        QTimer.singleShot(0, lambda: self._finish_mic(ok, txt))

    def _finish_mic(self, ok: bool, txt: str):
        self._wave_timer.stop()
        self.wave.setValue(10)
        self.lbl_status.setText("● Ready")
        self.lbl_status.setStyleSheet(f"color: {ThemeManager.tokens()['success']}; font-weight: 600;")
        if ok:
            self.process_command(txt)
        else:
            self.chat.add_message("Voice System", txt, is_user=False)

    def process_command(self, raw: str):
        self.chat.add_message("Parth", raw, is_user=True)
        self.chat.loading.setVisible(True)

        def _confirm(title: str, msg: str) -> bool:
            return QMessageBox.question(self, title, msg, QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes

        res = self.brain.process(raw, confirm_callback=_confirm)
        self.chat.loading.setVisible(False)
        self.chat.add_message(f"PENTHER ({res['source']})", res["reply"], is_user=False)
        self.voice.speak(res["reply"])
        self.store.add_activity("AI Assistant", f"{raw} -> {res['reply']}")
        if res.get("action"):
            self.brain_action.emit(res["action"])
        self.command_done.emit()
        if self.chk_cont.isChecked():
            QTimer.singleShot(900, self.start_mic)


# ==============================================================================
# 3. VISION CENTER
# ==============================================================================

class VisionPage(PageContainer):
    def __init__(self, store: PersistenceService, parent=None):
        super().__init__(
            "Vision Center — AI Eyes",
            "Permission-based camera feed, screenshot capture, and active screen understanding.",
            parent,
        )
        self.store = store
        self._cap = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._read_frame)

        top = DashboardCard(padding=12)
        row = QHBoxLayout()
        self.lbl_status = QLabel("● Camera Standby (Permission Required)")
        row.addWidget(self.lbl_status)
        row.addStretch()

        self.btn_cam = QPushButton("📷 Start Camera")
        self.btn_cam.setProperty("variant", "primary")
        self.btn_cam.clicked.connect(self._toggle_cam)
        row.addWidget(self.btn_cam)

        b_shot = QPushButton("📸 Capture Screenshot")
        b_shot.clicked.connect(self._analyze_shot)
        row.addWidget(b_shot)

        b_img = QPushButton("🖼 Open Image")
        b_img.clicked.connect(self._analyze_img)
        row.addWidget(b_img)
        top.body.addLayout(row)
        self.content.addWidget(top)

        split = QHBoxLayout()
        split.setSpacing(12)

        cam_card = DashboardCard(padding=12)
        self.preview = QLabel("Camera Standby\n\nClick 'Start Camera' to enable optical feed.")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(380, 270)
        cam_card.body.addWidget(self.preview, 1)
        split.addWidget(cam_card, 3)

        rep_card = DashboardCard(padding=14)
        rep_card.body.addWidget(QLabel("Vision Intelligence Report"))
        self.report = QLabel("Ready for Camera, Screenshot Analysis, or Screen Understanding.")
        self.report.setWordWrap(True)
        rep_card.body.addWidget(self.report, 1)
        split.addWidget(rep_card, 2)
        self.content.addLayout(split, 1)

    def _toggle_cam(self):
        if self._cap is not None:
            self._stop_cam()
            return
        ans = QMessageBox.question(self, "Camera Permission", "Allow Vision Center to access Webcam?", QMessageBox.Yes | QMessageBox.No)
        if ans != QMessageBox.Yes:
            return
        import cv2
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            self.report.setText("Webcam unavailable or busy.")
            return
        self._cap = cap
        self._timer.start(45)
        self.btn_cam.setText("⏹ Stop Camera")
        self.lbl_status.setText("● Camera Active (Local Only)")

    def _read_frame(self):
        if self._cap is None or not self.isVisible():
            return
        import cv2
        ok, frame = self._cap.read()
        if not ok:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        qimg = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        self.preview.setPixmap(QPixmap.fromImage(qimg).scaled(self.preview.width() - 8, self.preview.height() - 8, Qt.KeepAspectRatio))

    def _stop_cam(self):
        self._timer.stop()
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        self.btn_cam.setText("📷 Start Camera")
        self.lbl_status.setText("● Camera Off")
        self.preview.setPixmap(QPixmap())
        self.preview.setText("Camera Stopped")

    def _analyze_shot(self):
        path = WindowsControlService.take_screenshot()
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
        self.preview.setPixmap(QPixmap(path).scaled(380, 260, Qt.KeepAspectRatio))
        self.report.setText(f"Screenshot Saved:\n• {path}\n• Resolution: {w}×{h}\n• Size: {os.path.getsize(path)/1024:.1f} KB")
        self.store.add_activity("Vision", f"Captured screenshot ({w}x{h})")

    def _analyze_img(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if not path:
            return
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
            fmt = im.format
        self.preview.setPixmap(QPixmap(path).scaled(380, 260, Qt.KeepAspectRatio))
        self.report.setText(f"Image Analyzed:\n• File: {os.path.basename(path)}\n• Format: {fmt}\n• Dimensions: {w}×{h}")

    def show_screen_guidance(self, g: str):
        self.report.setText(g)

    def hideEvent(self, event):
        self._stop_cam()
        super().hideEvent(event)


# ==============================================================================
# 4. GESTURE CONTROL CENTER
# ==============================================================================

class GesturePage(PageContainer):
    def __init__(self, engine: GestureEngine, parent=None):
        super().__init__(
            "Gesture Control — AI Hands",
            "Low-CPU MediaPipe hand tracking for cursor movement, pinch click, scroll, drag & volume.",
            parent,
        )
        self.engine = engine

        top = DashboardCard(padding=12)
        row = QHBoxLayout()
        self.lbl_state = QLabel("● Stopped")
        self.lbl_gest = QLabel("Gesture: None")
        row.addWidget(self.lbl_state)
        row.addWidget(self.lbl_gest)
        row.addStretch()

        self.btn_start = QPushButton("🖐 Start Gesture Tracking")
        self.btn_start.setProperty("variant", "primary")
        self.btn_start.clicked.connect(self.toggle_start)
        row.addWidget(self.btn_start)

        self.btn_pause = QPushButton("⏸ Pause")
        self.btn_pause.clicked.connect(self._toggle_pause)
        row.addWidget(self.btn_pause)
        top.body.addLayout(row)
        self.content.addWidget(top)

        split = QHBoxLayout()
        split.setSpacing(12)

        cam_c = DashboardCard(padding=12)
        self.preview = QLabel("Gesture Camera Standby")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(400, 280)
        cam_c.body.addWidget(self.preview, 1)
        split.addWidget(cam_c, 3)

        guide_c = DashboardCard(padding=14)
        guide_c.body.addWidget(QLabel("Supported Hand Gestures"))
        guide = QLabel(
            "• Index Finger Up -> Move Cursor\n"
            "• Thumb + Index Pinch -> Left Click\n"
            "• 2 Fingers Up -> Scroll Up/Down\n"
            "• Closed Fist -> Drag & Drop\n"
            "• Open Palm -> Pause Tracking\n"
            "• 3 Fingers Up -> Volume Up"
        )
        guide.setWordWrap(True)
        guide_c.body.addWidget(guide)

        guide_c.body.addWidget(QLabel("Cursor Sensitivity"))
        s1 = QSlider(Qt.Horizontal)
        s1.setRange(6, 25)
        s1.setValue(14)
        s1.valueChanged.connect(lambda v: setattr(self.engine, "sensitivity", v / 10.0))
        guide_c.body.addWidget(s1)

        guide_c.body.addWidget(QLabel("Pinch Threshold"))
        s2 = QSlider(Qt.Horizontal)
        s2.setRange(25, 80)
        s2.setValue(45)
        s2.valueChanged.connect(lambda v: setattr(self.engine, "pinch_threshold", v / 1000.0))
        guide_c.body.addWidget(s2)
        guide_c.body.addStretch()
        split.addWidget(guide_c, 2)
        self.content.addLayout(split, 1)

        self.engine.frame_ready.connect(self._on_frame)
        self.engine.status_changed.connect(lambda s: self.lbl_state.setText(f"● {s}"))
        self.engine.gesture_changed.connect(lambda g: self.lbl_gest.setText(f"Gesture: {g}"))

    def toggle_start(self):
        if self.engine.active:
            self.engine.stop()
            self.btn_start.setText("🖐 Start Gesture Tracking")
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Gesture Tracking Stopped")
        else:
            ok, msg = self.engine.start()
            if ok:
                self.btn_start.setText("⏹ Stop Gesture Tracking")
            else:
                QMessageBox.warning(self, "Gesture AI", msg)

    def _toggle_pause(self):
        if self.engine.active:
            self.engine.set_paused(not self.engine.paused)
            self.btn_pause.setText("▶ Resume" if self.engine.paused else "⏸ Pause")

    def _on_frame(self, qimg: QImage):
        if self.isVisible():
            self.preview.setPixmap(
                QPixmap.fromImage(qimg).scaled(self.preview.width() - 8, self.preview.height() - 8, Qt.KeepAspectRatio)
            )


# ==============================================================================
# 5. HYBRID VOICE + GESTURE CONTROL CENTER
# ==============================================================================

class HybridControlPage(PageContainer):
    def __init__(self, engine: GestureEngine, voice_fn, parent=None):
        super().__init__(
            "Hybrid Control (Voice + Gesture)",
            "Operate your PC simultaneously using hand gestures and voice commands without conflicts.",
            parent,
        )
        self.engine = engine

        row = QHBoxLayout()
        row.setSpacing(12)
        self.c_voice = StatCard("Voice Channel", "Ready", "success")
        self.c_gest = StatCard("Gesture Channel", "Stopped", "primary")
        row.addWidget(self.c_voice, 1)
        row.addWidget(self.c_gest, 1)
        self.content.addLayout(row)

        card = DashboardCard(padding=16)
        card.body.addWidget(QLabel("Hybrid Quick Actions"))
        btns = QHBoxLayout()
        b1 = QPushButton("🎙 Speak Command ('click here' / 'stop gesture control')")
        b1.setProperty("variant", "primary")
        b1.clicked.connect(voice_fn)
        b2 = QPushButton("🖱 Trigger Hybrid Click")
        b2.clicked.connect(self.engine.hybrid_click)
        btns.addWidget(b1)
        btns.addWidget(b2)
        card.body.addLayout(btns)
        card.body.addWidget(
            QLabel(
                "How it works:\n"
                "1. Start Gesture Tracking to move the cursor with your index finger.\n"
                "2. Say 'click here' to click at the cursor without pinching.\n"
                "3. Say 'stop gesture control' anytime to pause/stop hand tracking."
            )
        )
        self.content.addWidget(card)
        self.content.addStretch()

        self.engine.status_changed.connect(lambda s: self.c_gest.set_value(s))


# ==============================================================================
# 6. AUTOMATION CENTER
# ==============================================================================

class AutomationPage(PageContainer):
    def __init__(self, store: PersistenceService, notify_fn, parent=None):
        super().__init__(
            "Automation Center",
            "Create and run safe Windows workflows with explicit user approval before execution.",
            parent,
        )
        self.store = store
        self.notify_fn = notify_fn
        self._cancelled = False

        builder = DashboardCard(padding=16)
        builder.body.addWidget(QLabel("Workflow Builder (Approval-First)"))
        r1 = QHBoxLayout()
        self.in_name = QLineEdit()
        self.in_name.setPlaceholderText("Workflow Name")
        self.in_app = QLineEdit()
        self.in_app.setPlaceholderText("App / URL (whatsapp, chrome, notepad)")
        r1.addWidget(self.in_name, 1)
        r1.addWidget(self.in_app, 1)
        builder.body.addLayout(r1)

        r2 = QHBoxLayout()
        self.in_text = QLineEdit()
        self.in_text.setPlaceholderText("Optional Text to Type")
        self.chk_enter = QCheckBox("Press Enter")
        b_save = QPushButton("Save Workflow")
        b_save.clicked.connect(self._save)
        b_run = QPushButton("▶ Run Now")
        b_run.setProperty("variant", "primary")
        b_run.clicked.connect(lambda: self._run(self.in_app.text(), self.in_text.text(), self.chk_enter.isChecked()))
        b_stop = QPushButton("⏹ Stop")
        b_stop.clicked.connect(self._stop)
        r2.addWidget(self.in_text, 1)
        r2.addWidget(self.chk_enter)
        r2.addWidget(b_save)
        r2.addWidget(b_run)
        r2.addWidget(b_stop)
        builder.body.addLayout(r2)
        self.content.addWidget(builder)

        lists = QHBoxLayout()
        lists.setSpacing(12)
        c1 = DashboardCard(padding=12)
        c1.body.addWidget(QLabel("Saved Workflows (Double-click to Run)"))
        self.auto_list = QListWidget()
        self.auto_list.itemDoubleClicked.connect(self._run_item)
        c1.body.addWidget(self.auto_list)
        lists.addWidget(c1, 1)

        c2 = DashboardCard(padding=12)
        c2.body.addWidget(QLabel("Execution History"))
        self.hist_list = QListWidget()
        c2.body.addWidget(self.hist_list)
        lists.addWidget(c2, 1)
        self.content.addLayout(lists, 1)

        self.lbl_status = QLabel("Status: Idle")
        self.content.addWidget(self.lbl_status)
        self._refresh()

    def _save(self):
        n, a = self.in_name.text().strip(), self.in_app.text().strip()
        if not n or not a:
            return
        self.store.state["automations"].append({"id": f"a_{len(self.store.state['automations'])+1}", "name": n, "app": a, "text": self.in_text.text().strip(), "enter": self.chk_enter.isChecked()})
        self.store.save()
        self._refresh()

    def _run_item(self, item: QListWidgetItem):
        idx = self.auto_list.row(item)
        autos = self.store.state.get("automations", [])
        if 0 <= idx < len(autos):
            a = autos[idx]
            self._run(a["app"], a.get("text", ""), a.get("enter", False))

    def _stop(self):
        self._cancelled = True
        self.lbl_status.setText("Status: Stopped")

    def _run(self, app: str, text: str, enter: bool):
        app, text = app.strip(), text.strip()
        if not app and not text:
            return
        if QMessageBox.question(self, "Approve Task", f"Run workflow?\nApp: {app or '-'}\nType: {text or '-'}\nEnter: {enter}", QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        self._cancelled = False
        res = WindowsControlService.launch_pc_app(app) if app else "Active Window"
        if text and not self._cancelled:
            def _type():
                if self._cancelled:
                    return
                import pyautogui
                pyautogui.write(text, interval=0.03)
                if enter:
                    pyautogui.press("enter")
                self._record(f"{res} + Typed '{text}'")
            QTimer.singleShot(1300 if app else 250, _type)
        else:
            self._record(res)

    def _record(self, msg: str):
        self.lbl_status.setText(f"Status: {msg}")
        self.store.state["automation_history"].insert(0, f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
        self.store.save()
        self.store.add_activity("Automation", msg)
        self.notify_fn("Automation Complete", msg)
        self._refresh()

    def _refresh(self):
        self.auto_list.clear()
        for a in self.store.state.get("automations", []):
            self.auto_list.addItem(f"▶ {a['name']} ({a['app']})")
        self.hist_list.clear()
        for h in self.store.state.get("automation_history", []):
            self.hist_list.addItem(h)


# ==============================================================================
# 7. 8-AGENT SPECIALIST CENTER
# ==============================================================================

class AgentsPage(PageContainer):
    def __init__(self, agents: SpecialistAgentsService, parent=None):
        super().__init__(
            "8-Agent Specialist Center",
            "Assign tasks to specialized local agents operating within strict permission boundaries.",
            parent,
        )
        self.agents = agents
        self._selected = SpecialistAgentsService.AGENTS[0][0]

        grid = QGridLayout()
        grid.setSpacing(10)
        for i, (name, desc, _) in enumerate(SpecialistAgentsService.AGENTS):
            c = DashboardCard(padding=12)
            b = QPushButton(name)
            b.clicked.connect(lambda _=False, n=name: self._select(n))
            d = QLabel(desc)
            d.setWordWrap(True)
            d.setStyleSheet(f"color: {ThemeManager.tokens()['text_muted']}; font-size: 11.5px;")
            c.body.addWidget(b)
            c.body.addWidget(d)
            grid.addWidget(c, i // 4, i % 4)
        self.content.addLayout(grid)

        bar = DashboardCard(padding=12)
        row = QHBoxLayout()
        self.lbl_sel = QLabel(f"Active: {self._selected}")
        self.lbl_sel.setStyleSheet("font-weight: 700;")
        row.addWidget(self.lbl_sel)
        self.in_task = QLineEdit()
        self.in_task.setPlaceholderText("Assign task to specialist agent...")
        self.in_task.returnPressed.connect(self._run)
        row.addWidget(self.in_task, 1)
        b_go = QPushButton("Assign Task")
        b_go.setProperty("variant", "primary")
        b_go.clicked.connect(self._run)
        row.addWidget(b_go)
        bar.body.addLayout(row)
        self.content.addWidget(bar)

        self.resp_list = QListWidget()
        self.content.addWidget(self.resp_list, 1)

    def _select(self, name: str):
        self._selected = name
        self.lbl_sel.setText(f"Active: {name}")

    def _run(self):
        t = self.in_task.text().strip()
        if not t:
            return
        self.in_task.clear()
        res = self.agents.run_agent(self._selected, t)
        self.resp_list.insertItem(0, f"[{self._selected}] {res}")
