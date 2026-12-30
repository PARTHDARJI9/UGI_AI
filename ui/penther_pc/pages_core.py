"""
PENTHER PC Modules 1 to 7:
1. DashboardPage
2. VoiceLanguagePage
3. VisionCenterPage
4. AutomationCenterPage
5. AgentCenterPage (8-Agent Specialist Center)
6. SecurityVaultPage
7. MemoryVaultPage
"""

import os
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ui.penther_pc.ai_brain import AiBrain
from ui.penther_pc.services import (
    PersistenceService,
    SecurityVaultService,
    SpecialistAgentsService,
    SystemTelemetryService,
    VoiceService,
    WindowsControlService,
)
from ui.penther_pc.theme import HolographicOrbWidget, HudPanel, UgiTheme


# ==============================================================================
# 1. DASHBOARD SCREEN
# ==============================================================================

class DashboardPage(QScrollArea):
    navigate_requested = Signal(int)
    command_requested = Signal(str)
    orb_clicked = Signal()

    def __init__(self, store: PersistenceService, parent=None):
        super().__init__(parent)
        self.store = store
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet("background: transparent;")

        root_w = QWidget()
        root_w.setStyleSheet("background: transparent;")
        lay = QVBoxLayout(root_w)
        lay.setContentsMargins(6, 4, 6, 12)
        lay.setSpacing(12)

        # Welcome + Holographic Orb + Statuses
        hero = HudPanel(cut_size=12)
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(16, 14, 16, 14)
        hl.setSpacing(18)

        self.orb = HolographicOrbWidget(118)
        self.orb.clicked.connect(self.orb_clicked.emit)
        hl.addWidget(self.orb)

        info_col = QVBoxLayout()
        hr = datetime.now().hour
        greet = "GOOD MORNING" if hr < 12 else ("GOOD AFTERNOON" if hr < 17 else "GOOD EVENING")
        self.lbl_welcome = QLabel(f"{greet}, PARTH  •  PENTHER COMMAND CENTER")
        self.lbl_welcome.setStyleSheet("color: #5EEBFF; font-family: 'Consolas'; font-weight: bold; font-size: 15px;")
        info_col.addWidget(self.lbl_welcome)

        self.lbl_statuses = QLabel(
            "● AI CORE: ONLINE    ● VOICE: STANDBY    ● PC BRIDGE: LOCAL READY    ● GPU: CHECKING"
        )
        self.lbl_statuses.setStyleSheet("color: #2EE6A6; font-family: 'Consolas'; font-size: 11.5px;")
        info_col.addWidget(self.lbl_statuses)

        # Quick command input
        cmd_row = QHBoxLayout()
        self.quick_input = QLineEdit()
        self.quick_input.setPlaceholderText("કમાન્ડ લખો (Open WhatsApp, Open Chrome, Take Screenshot, Explain screen)...")
        self.quick_input.returnPressed.connect(self._emit_cmd)
        cmd_row.addWidget(self.quick_input, 1)
        btn_go = QPushButton("EXECUTE")
        btn_go.clicked.connect(self._emit_cmd)
        cmd_row.addWidget(btn_go)
        info_col.addLayout(cmd_row)

        hl.addLayout(info_col, 1)
        lay.addWidget(hero)

        # Live Telemetry Grid (6 real cards)
        t_grid = QGridLayout()
        t_grid.setSpacing(10)
        self.v_cpu = self._stat_card(t_grid, 0, 0, "CPU USAGE", "--%", "#5EEBFF")
        self.v_gpu = self._stat_card(t_grid, 0, 1, "GPU STATUS", "Checking...", "#8B6BFF")
        self.v_ram = self._stat_card(t_grid, 0, 2, "RAM USAGE", "--%", "#2EE6A6")
        self.v_disk = self._stat_card(t_grid, 1, 0, "STORAGE", "--%", "#38BDF8")
        self.v_bat = self._stat_card(t_grid, 1, 1, "BATTERY", "--", "#FFB020")
        self.v_net = self._stat_card(t_grid, 1, 2, "NETWORK", "-- MB", "#FF2E4D")
        lay.addLayout(t_grid)

        # Quick Action Buttons
        qa_panel = HudPanel(cut_size=8)
        ql = QGridLayout(qa_panel)
        ql.setContentsMargins(12, 10, 12, 10)
        ql.setSpacing(8)
        actions = [
            ("🎙 VOICE ASSISTANT", lambda: self.navigate_requested.emit(1)),
            ("👁 VISION & SCREEN AI", lambda: self.navigate_requested.emit(2)),
            ("🤖 AUTOMATION", lambda: self.navigate_requested.emit(3)),
            ("🧠 8 SPECIALISTS", lambda: self.navigate_requested.emit(4)),
            ("💬 OPEN WHATSAPP", lambda: self.command_requested.emit("open whatsapp")),
            ("🌐 OPEN CHROME", lambda: self.command_requested.emit("open chrome")),
            ("📸 SCREENSHOT", lambda: self.command_requested.emit("take screenshot")),
            ("🔐 SECURITY VAULT", lambda: self.navigate_requested.emit(5)),
        ]
        for i, (txt, fn) in enumerate(actions):
            b = QPushButton(txt)
            b.setMinimumHeight(36)
            b.clicked.connect(fn)
            ql.addWidget(b, i // 4, i % 4)
        lay.addWidget(qa_panel)

        # Bottom row: Active Specialist Agents + Recent Activities
        bottom = QHBoxLayout()
        bottom.setSpacing(10)

        ag_panel = HudPanel(cut_size=8)
        agl = QVBoxLayout(ag_panel)
        agl.setContentsMargins(12, 10, 12, 10)
        agl.addWidget(QLabel("ACTIVE 8-AGENT SPECIALISTS"))
        self.agents_summary = QLabel(
            "• Executive  • Coding  • Automation  • Research\n"
            "• File       • Security • Vision     • Planner"
        )
        self.agents_summary.setStyleSheet("color: #B4CCE0; font-family: 'Consolas'; font-size: 11.5px;")
        agl.addWidget(self.agents_summary)
        agl.addStretch()
        bottom.addWidget(ag_panel, 1)

        act_panel = HudPanel(cut_size=8)
        acl = QVBoxLayout(act_panel)
        acl.setContentsMargins(12, 10, 12, 10)
        acl.addWidget(QLabel("RECENT AI ACTIVITIES"))
        self.recent_list = QListWidget()
        self.recent_list.setMaximumHeight(120)
        acl.addWidget(self.recent_list)
        bottom.addWidget(act_panel, 1)

        lay.addLayout(bottom)
        self.setWidget(root_w)
        self.refresh_activities()

    def _stat_card(self, grid: QGridLayout, r: int, c: int, title: str, initial: str, accent: str) -> QLabel:
        p = HudPanel(accent, cut_size=8)
        pl = QVBoxLayout(p)
        pl.setContentsMargins(10, 8, 10, 8)
        t = QLabel(title)
        t.setStyleSheet("color: #6B7C8F; font-family: 'Consolas'; font-size: 10px; font-weight: bold;")
        v = QLabel(initial)
        v.setStyleSheet(f"color: {accent}; font-family: 'Consolas'; font-size: 14px; font-weight: bold;")
        pl.addWidget(t)
        pl.addWidget(v)
        grid.addWidget(p, r, c)
        return v

    def _emit_cmd(self):
        txt = self.quick_input.text().strip()
        if txt:
            self.quick_input.clear()
            self.command_requested.emit(txt)

    def update_telemetry(self, snap: dict, gpu_str: str):
        self.v_cpu.setText(f"{snap['cpu']}% ({snap['cores']}C)")
        self.v_gpu.setText(gpu_str)
        self.v_ram.setText(f"{snap['ram_pct']}% ({snap['ram_used_gb']:.1f}/{snap['ram_total_gb']:.0f}G)")
        self.v_disk.setText(f"{snap['disk_pct']}% ({snap['disk_free_gb']:.0f}G free)")
        bat = snap["battery_pct"]
        self.v_bat.setText(f"{bat}% {'⚡' if snap['battery_charging'] else ''}" if bat is not None else "AC Power")
        self.v_net.setText(f"↑{snap['net_sent_mb']:.0f}M ↓{snap['net_recv_mb']:.0f}M")
        self.lbl_statuses.setText(
            f"● AI CORE: ONLINE    ● VOICE: {'SPEAKING' if self.orb._active else 'READY'}    "
            f"● IP: PROTECTED (Hidden)    ● GPU: {gpu_str}"
        )

    def refresh_activities(self):
        self.recent_list.clear()
        acts = self.store.state.get("recent_activities", [])
        if not acts:
            self.recent_list.addItem("No recent activities yet.")
        else:
            for a in acts[:8]:
                self.recent_list.addItem(a)


# ==============================================================================
# 2. VOICE & AI LANGUAGE
# ==============================================================================

class VoiceLanguagePage(QWidget):
    command_executed = Signal(str, str)
    glow_requested = Signal()
    brain_action_requested = Signal(str)

    def __init__(self, store: PersistenceService, voice: VoiceService, brain: AiBrain, parent=None):
        super().__init__(parent)
        self.store = store
        self.voice = voice
        self.brain = brain
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        hdr = HudPanel(cut_size=8)
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(12, 8, 12, 8)
        self.lbl_state = QLabel("● VOICE STATUS: READY")
        self.lbl_state.setStyleSheet("color: #2EE6A6; font-family: 'Consolas'; font-weight: bold;")
        hl.addWidget(self.lbl_state)
        hl.addStretch()

        self.model_combo = QComboBox()
        self.model_combo.addItems(AiBrain.MODELS)
        self.model_combo.setCurrentText(self.brain.selected_model)
        self.model_combo.currentTextChanged.connect(self.brain.set_model)
        hl.addWidget(QLabel("Brain:"))
        hl.addWidget(self.model_combo)

        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["Gujarati-English Mix", "Gujarati", "English", "Hindi"])
        self.lang_combo.setCurrentText(self.store.state.get("language", "Gujarati-English Mix"))
        self.lang_combo.currentTextChanged.connect(self._save_lang)
        hl.addWidget(QLabel("Lang:"))
        hl.addWidget(self.lang_combo)

        self.chk_cont = QCheckBox("Continuous")
        hl.addWidget(self.chk_cont)

        self.chk_tts = QCheckBox("Speak")
        self.chk_tts.toggled.connect(self._toggle_tts)
        hl.addWidget(self.chk_tts)
        lay.addWidget(hdr)

        # Waveform + Large Mic Button
        mic_panel = HudPanel(cut_size=10)
        ml = QHBoxLayout(mic_panel)
        ml.setContentsMargins(14, 10, 14, 10)
        self.btn_mic = QPushButton("🎙 TAP TO SPEAK (MICROPHONE)")
        self.btn_mic.setMinimumHeight(46)
        self.btn_mic.clicked.connect(self._start_mic)
        ml.addWidget(self.btn_mic)

        self.wave_bar = QProgressBar()
        self.wave_bar.setRange(0, 100)
        self.wave_bar.setValue(12)
        self.wave_bar.setFormat("VOICE WAVEFORM")
        ml.addWidget(self.wave_bar, 1)

        ml.addWidget(QLabel("Speed:"))
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(6, 16)
        self.speed_slider.setValue(int(float(self.store.state.get("voice_speed", 1.0)) * 10))
        self.speed_slider.setFixedWidth(100)
        self.speed_slider.valueChanged.connect(lambda v: self._set_state("voice_speed", v / 10.0))
        ml.addWidget(self.speed_slider)
        lay.addWidget(mic_panel)

        self.chat_list = QListWidget()
        self.append_msg(
            "PENTHER",
            "નમસ્તે Parth! 'Open Chrome', 'Open WhatsApp', 'Search Google ...', 'Take Screenshot', 'Lock My PC', અથવા 'Open Settings' બોલો કે લખો.",
        )
        lay.addWidget(self.chat_list, 1)

        row = QHBoxLayout()
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("Gujarati / English / Hindi કમાન્ડ લખો...")
        self.input_box.returnPressed.connect(self._on_send)
        row.addWidget(self.input_box, 1)
        btn_send = QPushButton("SEND")
        btn_send.clicked.connect(self._on_send)
        row.addWidget(btn_send)
        lay.addLayout(row)

        self._wave_timer = QTimer(self)
        self._wave_timer.timeout.connect(self._pulse_wave)
        self._wave_val = 15

    def _save_lang(self, txt: str):
        self.store.state["language"] = txt
        self.store.save()

    def _set_state(self, k: str, v):
        self.store.state[k] = v
        self.store.save()

    def _toggle_tts(self, on: bool):
        self.voice.tts_enabled = on

    def _pulse_wave(self):
        self._wave_val = (self._wave_val + 27) % 100
        self.wave_bar.setValue(max(15, self._wave_val))

    def _start_mic(self):
        self.lbl_state.setText("● LISTENING...")
        self.lbl_state.setStyleSheet("color: #FF2E4D; font-family: 'Consolas'; font-weight: bold;")
        self._wave_timer.start(80)
        self.glow_requested.emit()
        self.voice.listen_once(self.lang_combo.currentText(), self._on_mic_result)

    def _on_mic_result(self, ok: bool, text: str):
        QTimer.singleShot(0, lambda: self._finish_mic(ok, text))

    def _finish_mic(self, ok: bool, text: str):
        self._wave_timer.stop()
        self.wave_bar.setValue(12)
        self.lbl_state.setText("● VOICE STATUS: READY")
        self.lbl_state.setStyleSheet("color: #2EE6A6; font-family: 'Consolas'; font-weight: bold;")
        if ok:
            self.input_box.setText(text)
            self._on_send()
        else:
            self.append_msg("SYSTEM", text)

    def _on_send(self):
        txt = self.input_box.text().strip()
        if not txt:
            return
        self.input_box.clear()
        self.process_command(txt)

    def process_command(self, raw: str):
        self.append_msg("PARTH", raw)

        def _confirm(title: str, msg: str) -> bool:
            return QMessageBox.question(self, title, msg, QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes

        res = self.brain.process(raw, confirm_callback=_confirm)
        reply = res["reply"]
        src = res["source"]
        self.append_msg(f"PENTHER ({src})", reply)
        self.voice.speak(reply)
        self.store.add_activity("AI Brain", f"{raw} -> {reply}")
        if res.get("action"):
            self.brain_action_requested.emit(res["action"])
        self.command_executed.emit(raw, reply)
        if self.chk_cont.isChecked():
            QTimer.singleShot(900, self._start_mic)

    def append_msg(self, sender: str, text: str):
        if self.chat_list.count() >= 200:
            self.chat_list.takeItem(0)
        item = QListWidgetItem(f"[{sender}]  {text}")
        item.setForeground(QColor("#5EEBFF" if sender == "PENTHER" else "#EAF6FF"))
        self.chat_list.addItem(item)
        self.chat_list.scrollToBottom()


# ==============================================================================
# 3. VISION CENTER
# ==============================================================================

class VisionCenterPage(QWidget):
    def __init__(self, store: PersistenceService, parent=None):
        super().__init__(parent)
        self.store = store
        self._cap = None
        self._cam_timer = QTimer(self)
        self._cam_timer.timeout.connect(self._read_frame)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        top = HudPanel(cut_size=8)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(12, 8, 12, 8)
        self.lbl_cam_status = QLabel("● CAMERA: OFF (Permission Required)")
        self.lbl_cam_status.setStyleSheet("color: #FFB020; font-family: 'Consolas'; font-weight: bold;")
        tl.addWidget(self.lbl_cam_status)
        tl.addStretch()

        self.btn_cam = QPushButton("📷 START CAMERA")
        self.btn_cam.clicked.connect(self._toggle_camera)
        tl.addWidget(self.btn_cam)

        btn_shot = QPushButton("📸 ANALYZE SCREENSHOT")
        btn_shot.clicked.connect(self._analyze_screenshot)
        tl.addWidget(btn_shot)

        btn_img = QPushButton("🖼 ANALYZE IMAGE")
        btn_img.clicked.connect(self._analyze_image_file)
        tl.addWidget(btn_img)
        lay.addWidget(top)

        body = QHBoxLayout()
        cam_panel = HudPanel(cut_size=10)
        cl = QVBoxLayout(cam_panel)
        cl.setContentsMargins(10, 10, 10, 10)
        self.preview_lbl = QLabel("CAMERA STANDBY\n\nClick 'START CAMERA' to grant optical sensor access.")
        self.preview_lbl.setAlignment(Qt.AlignCenter)
        self.preview_lbl.setMinimumSize(360, 260)
        self.preview_lbl.setStyleSheet("color: #6B7C8F; font-family: 'Consolas';")
        cl.addWidget(self.preview_lbl, 1)
        body.addWidget(cam_panel, 3)

        rep_panel = HudPanel("#2EE6A6", cut_size=10)
        rl = QVBoxLayout(rep_panel)
        rl.setContentsMargins(12, 12, 12, 12)
        rl.addWidget(QLabel("VISION INTELLIGENCE REPORT"))
        self.report_lbl = QLabel("Ready for Camera, Screenshot, or Screen Understanding.")
        self.report_lbl.setWordWrap(True)
        self.report_lbl.setStyleSheet("color: #B4CCE0; font-size: 12.5px;")
        rl.addWidget(self.report_lbl, 1)
        body.addWidget(rep_panel, 2)
        lay.addLayout(body, 1)

    def _toggle_camera(self):
        if self._cap is not None:
            self._stop_camera()
            return
        ans = QMessageBox.question(
            self, "Camera Permission", "શું તમે Vision Center માટે Webcam ચાલુ કરવાની મંજૂરી આપો છો?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if ans != QMessageBox.Yes:
            return
        try:
            import cv2
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                self.lbl_cam_status.setText("● CAMERA: UNAVAILABLE")
                self.report_lbl.setText("Webcam મળ્યો નથી અથવા બીજી એપમાં વ્યસ્ત છે.")
                return
            self._cap = cap
            self._cam_timer.start(45)
            self.btn_cam.setText("⏹ STOP CAMERA")
            self.lbl_cam_status.setText("● CAMERA: LIVE ACTIVE")
            self.lbl_cam_status.setStyleSheet("color: #FF2E4D; font-family: 'Consolas'; font-weight: bold;")
        except Exception as e:
            self.report_lbl.setText(f"Camera error: {e}")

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
        pix = QPixmap.fromImage(qimg).scaled(
            self.preview_lbl.width() - 8, self.preview_lbl.height() - 8, Qt.KeepAspectRatio
        )
        self.preview_lbl.setPixmap(pix)

    def _stop_camera(self):
        self._cam_timer.stop()
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None
        self.btn_cam.setText("📷 START CAMERA")
        self.lbl_cam_status.setText("● CAMERA: OFF")
        self.lbl_cam_status.setStyleSheet("color: #FFB020; font-family: 'Consolas'; font-weight: bold;")
        self.preview_lbl.setPixmap(QPixmap())
        self.preview_lbl.setText("CAMERA STOPPED")

    def _analyze_screenshot(self):
        path = WindowsControlService.take_screenshot()
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
        size_kb = os.path.getsize(path) / 1024.0
        self.report_lbl.setText(
            f"Screenshot Captured:\n• Path: {path}\n• Resolution: {w}×{h}\n• Size: {size_kb:.1f} KB\n"
            "• OCR note: Offline Tesseract binary not bundled; image metadata & preview verified."
        )
        self.preview_lbl.setPixmap(QPixmap(path).scaled(380, 260, Qt.KeepAspectRatio))
        self.store.add_activity("Vision", f"Analyzed screenshot ({w}x{h})")

    def _analyze_image_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if not path:
            return
        from PIL import Image
        with Image.open(path) as im:
            w, h = im.size
            fmt = im.format
        self.preview_lbl.setPixmap(QPixmap(path).scaled(380, 260, Qt.KeepAspectRatio))
        self.report_lbl.setText(f"Image Loaded:\n• File: {os.path.basename(path)}\n• Format: {fmt}\n• Dimensions: {w}×{h}")

    def show_screen_guidance(self, guidance: str):
        self.report_lbl.setText(guidance)

    def hideEvent(self, event):
        self._stop_camera()
        super().hideEvent(event)


# ==============================================================================
# 4. AUTOMATION CENTER
# ==============================================================================

class AutomationCenterPage(QWidget):
    def __init__(self, store: PersistenceService, notify_fn, parent=None):
        super().__init__(parent)
        self.store = store
        self.notify_fn = notify_fn
        self._cancelled = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        builder = HudPanel("#2EE6A6", cut_size=10)
        bl = QVBoxLayout(builder)
        bl.setContentsMargins(12, 10, 12, 10)
        bl.addWidget(QLabel("CREATE / RUN SAFE WINDOWS AUTOMATION (APPROVAL REQUIRED)"))

        row1 = QHBoxLayout()
        self.in_name = QLineEdit()
        self.in_name.setPlaceholderText("Automation Name (e.g. Open WhatsApp)")
        self.in_app = QLineEdit()
        self.in_app.setPlaceholderText("App / URL (whatsapp, chrome, notepad)")
        row1.addWidget(self.in_name, 1)
        row1.addWidget(self.in_app, 1)
        bl.addLayout(row1)

        row2 = QHBoxLayout()
        self.in_text = QLineEdit()
        self.in_text.setPlaceholderText("Optional Text to Type")
        self.chk_enter = QCheckBox("Press Enter")
        btn_save = QPushButton("+ SAVE")
        btn_save.clicked.connect(self._save_automation)
        btn_run = QPushButton("▶ RUN NOW")
        btn_run.clicked.connect(lambda: self._run_with_approval(self.in_app.text(), self.in_text.text(), self.chk_enter.isChecked()))
        btn_stop = QPushButton("⏹ STOP")
        btn_stop.clicked.connect(self._stop)
        row2.addWidget(self.in_text, 1)
        row2.addWidget(self.chk_enter)
        row2.addWidget(btn_save)
        row2.addWidget(btn_run)
        row2.addWidget(btn_stop)
        bl.addLayout(row2)
        lay.addWidget(builder)

        lists_row = QHBoxLayout()
        self.auto_list = QListWidget()
        self.auto_list.itemDoubleClicked.connect(self._run_selected)
        self.hist_list = QListWidget()
        lists_row.addWidget(self.auto_list, 1)
        lists_row.addWidget(self.hist_list, 1)
        lay.addLayout(lists_row, 1)

        self.lbl_status = QLabel("Status: Idle")
        self.lbl_status.setStyleSheet("color: #5EEBFF; font-family: 'Consolas';")
        lay.addWidget(self.lbl_status)
        self._refresh()

    def _save_automation(self):
        name = self.in_name.text().strip()
        app = self.in_app.text().strip()
        if not name or not app:
            return
        self.store.state["automations"].append({
            "id": f"auto_{len(self.store.state['automations'])+1}",
            "name": name,
            "app": app,
            "text": self.in_text.text().strip(),
            "enter": self.chk_enter.isChecked(),
        })
        self.store.save()
        self._refresh()

    def _run_selected(self, item: QListWidgetItem):
        idx = self.auto_list.row(item)
        autos = self.store.state.get("automations", [])
        if 0 <= idx < len(autos):
            a = autos[idx]
            self._run_with_approval(a["app"], a.get("text", ""), a.get("enter", False))

    def _stop(self):
        self._cancelled = True
        self.lbl_status.setText("Status: Stopped by user")

    def _run_with_approval(self, app: str, text: str, enter: bool):
        app, text = app.strip(), text.strip()
        if not app and not text:
            return
        ans = QMessageBox.question(
            self,
            "AI Task Approval",
            f"તમારી મંજૂરી જોઈએ છે:\n• App: {app or '-'}\n• Type: {text or '-'}\n• Enter: {enter}",
            QMessageBox.Yes | QMessageBox.No,
        )
        if ans != QMessageBox.Yes:
            self.lbl_status.setText("Status: Cancelled (Not approved)")
            return
        self._cancelled = False
        res = WindowsControlService.launch_pc_app(app) if app else "Active Window"
        if text and not self._cancelled:
            def _type():
                if self._cancelled:
                    return
                try:
                    import pyautogui
                    pyautogui.write(text, interval=0.03)
                    if enter:
                        pyautogui.press("enter")
                    self._record(f"{res} + Typed '{text}'")
                except Exception as e:
                    self._record(f"Typing error: {e}")

            QTimer.singleShot(1300 if app else 250, _type)
        else:
            self._record(res)

    def _record(self, msg: str):
        self.lbl_status.setText(f"Status: {msg}")
        self.store.state["automation_history"].insert(0, f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
        del self.store.state["automation_history"][40:]
        self.store.save()
        self.store.add_activity("Automation", msg)
        self.notify_fn("AI TASK DONE", msg)
        self._refresh()

    def _refresh(self):
        self.auto_list.clear()
        for a in self.store.state.get("automations", []):
            self.auto_list.addItem(f"▶ {a['name']}  ({a['app']})  [Double-click to Run]")
        self.hist_list.clear()
        for h in self.store.state.get("automation_history", []):
            self.hist_list.addItem(h)


# ==============================================================================
# 5. 8-AGENT SPECIALIST CENTER
# ==============================================================================

class AgentCenterPage(QWidget):
    def __init__(self, agents_svc: SpecialistAgentsService, parent=None):
        super().__init__(parent)
        self.agents_svc = agents_svc
        self._selected_agent = SpecialistAgentsService.AGENTS[0][0]

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        grid = QGridLayout()
        grid.setSpacing(8)
        for i, (name, desc, col) in enumerate(SpecialistAgentsService.AGENTS):
            p = HudPanel(col, cut_size=8)
            pl = QVBoxLayout(p)
            pl.setContentsMargins(10, 8, 10, 8)
            btn = QPushButton(f"● {name}")
            btn.clicked.connect(lambda _=False, n=name: self._select_agent(n))
            d = QLabel(desc)
            d.setWordWrap(True)
            d.setStyleSheet("color: #6B7C8F; font-size: 10.5px;")
            pl.addWidget(btn)
            pl.addWidget(d)
            grid.addWidget(p, i // 4, i % 4)
        lay.addLayout(grid)

        row = QHBoxLayout()
        self.lbl_sel = QLabel(f"Selected: {self._selected_agent}")
        self.lbl_sel.setStyleSheet("color: #5EEBFF; font-family: 'Consolas'; font-weight: bold;")
        row.addWidget(self.lbl_sel)
        self.task_in = QLineEdit()
        self.task_in.setPlaceholderText("Assign task to selected specialist agent...")
        self.task_in.returnPressed.connect(self._run_agent)
        row.addWidget(self.task_in, 1)
        btn_go = QPushButton("ASSIGN TASK")
        btn_go.clicked.connect(self._run_agent)
        row.addWidget(btn_go)
        lay.addLayout(row)

        self.resp_list = QListWidget()
        lay.addWidget(self.resp_list, 1)

    def _select_agent(self, name: str):
        self._selected_agent = name
        self.lbl_sel.setText(f"Selected: {name}")

    def _run_agent(self):
        t = self.task_in.text().strip()
        if not t:
            return
        self.task_in.clear()
        res = self.agents_svc.run_agent(self._selected_agent, t)
        self.resp_list.insertItem(0, f"[{self._selected_agent}] {res}")


# ==============================================================================
# 6. SECURITY & VAULT
# ==============================================================================

class SecurityVaultPage(QWidget):
    vault_state_changed = Signal()

    def __init__(self, store: PersistenceService, sec: SecurityVaultService, parent=None):
        super().__init__(parent)
        self.store = store
        self.sec = sec
        self._pattern_seq = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        top = HudPanel("#FF2E4D", cut_size=8)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(12, 8, 12, 8)
        self.lbl_status = QLabel()
        tl.addWidget(self.lbl_status)
        tl.addStretch()
        btn_lock = QPushButton("🔒 LOCK VAULT")
        btn_lock.clicked.connect(self._lock)
        tl.addWidget(btn_lock)
        btn_scan = QPushButton("🛡 SCAN APPS")
        btn_scan.clicked.connect(self._scan_apps)
        tl.addWidget(btn_scan)
        lay.addWidget(top)

        mid = QHBoxLayout()
        # Left: Master PIN + 3x3 Pattern Lock
        auth_panel = HudPanel(cut_size=10)
        al = QVBoxLayout(auth_panel)
        al.setContentsMargins(12, 10, 12, 10)
        al.addWidget(QLabel("MASTER PIN & PATTERN AUTHENTICATION (PBKDF2)"))
        self.pin_in = QLineEdit()
        self.pin_in.setEchoMode(QLineEdit.Password)
        self.pin_in.setPlaceholderText("Enter 4+ digit PIN (0000 rejected)")
        al.addWidget(self.pin_in)

        pin_row = QHBoxLayout()
        b_set = QPushButton("SET PIN")
        b_set.clicked.connect(self._set_pin)
        b_ver = QPushButton("UNLOCK WITH PIN")
        b_ver.clicked.connect(self._verify_pin)
        pin_row.addWidget(b_set)
        pin_row.addWidget(b_ver)
        al.addLayout(pin_row)

        al.addWidget(QLabel("3×3 PATTERN LOCK:"))
        pg = QGridLayout()
        for i in range(1, 10):
            pb = QPushButton(str(i))
            pb.setFixedSize(44, 38)
            pb.clicked.connect(lambda _=False, n=i: self._tap_pattern(n))
            pg.addWidget(pb, (i - 1) // 3, (i - 1) % 3)
        al.addLayout(pg)

        pat_row = QHBoxLayout()
        self.lbl_pat = QLabel("Pattern: (empty)")
        b_pset = QPushButton("SET PATTERN")
        b_pset.clicked.connect(self._set_pattern)
        b_pver = QPushButton("UNLOCK PATTERN")
        b_pver.clicked.connect(self._verify_pattern)
        b_pclr = QPushButton("CLEAR")
        b_pclr.clicked.connect(self._clear_pattern)
        pat_row.addWidget(self.lbl_pat)
        pat_row.addWidget(b_pset)
        pat_row.addWidget(b_pver)
        pat_row.addWidget(b_pclr)
        al.addLayout(pat_row)
        mid.addWidget(auth_panel, 1)

        # Right: Security Audit Log & App Guard
        audit_panel = HudPanel(cut_size=10)
        aul = QVBoxLayout(audit_panel)
        aul.setContentsMargins(12, 10, 12, 10)
        aul.addWidget(QLabel("SECURITY AUDIT LOG & RUNNING PROCESS GUARD"))
        self.audit_list = QListWidget()
        aul.addWidget(self.audit_list, 1)
        mid.addWidget(audit_panel, 1)

        lay.addLayout(mid, 1)
        self._refresh()

    def _set_pin(self):
        ok, msg = self.sec.set_master_pin(self.pin_in.text())
        self.pin_in.clear()
        QMessageBox.information(self, "Security", msg)
        self._refresh()
        self.vault_state_changed.emit()

    def _verify_pin(self):
        ok, msg = self.sec.verify_pin(self.pin_in.text())
        self.pin_in.clear()
        QMessageBox.information(self, "Security", msg)
        self._refresh()
        self.vault_state_changed.emit()

    def _tap_pattern(self, n: int):
        if str(n) not in self._pattern_seq:
            self._pattern_seq.append(str(n))
        self.lbl_pat.setText("Pattern: " + "-".join(self._pattern_seq))

    def _clear_pattern(self):
        self._pattern_seq.clear()
        self.lbl_pat.setText("Pattern: (empty)")

    def _set_pattern(self):
        ok, msg = self.sec.set_pattern("".join(self._pattern_seq))
        self._clear_pattern()
        QMessageBox.information(self, "Pattern", msg)
        self._refresh()

    def _verify_pattern(self):
        ok, msg = self.sec.verify_pattern("".join(self._pattern_seq))
        self._clear_pattern()
        QMessageBox.information(self, "Pattern", msg)
        self._refresh()
        self.vault_state_changed.emit()

    def _lock(self):
        self.sec.lock()
        self._refresh()
        self.vault_state_changed.emit()

    def _scan_apps(self):
        for line in self.sec.scan_startup_and_high_mem_apps():
            self.store.add_audit("PROCESS_GUARD", line)
        self._refresh()

    def _refresh(self):
        state = "🔓 VAULT UNLOCKED (AES/Fernet Active)" if self.sec.unlocked else "🔒 VAULT LOCKED"
        self.lbl_status.setText(f"{state}  |  Master PIN: {'SET' if self.sec.has_master_pin() else 'NOT SET'}")
        self.lbl_status.setStyleSheet(
            f"color: {'#2EE6A6' if self.sec.unlocked else '#FF2E4D'}; font-family: 'Consolas'; font-weight: bold;"
        )
        self.audit_list.clear()
        for entry in self.store.state.get("audit_log", []):
            self.audit_list.addItem(entry)


# ==============================================================================
# 7. MEMORY VAULT (CHRONOS MEMORY)
# ==============================================================================

class MemoryVaultPage(QWidget):
    def __init__(self, sec: SecurityVaultService, parent=None):
        super().__init__(parent)
        self.sec = sec
        self._items: list[dict] = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        top = HudPanel(cut_size=8)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(12, 8, 12, 8)
        self.lbl_enc = QLabel()
        tl.addWidget(self.lbl_enc)
        tl.addStretch()
        self.search_in = QLineEdit()
        self.search_in.setPlaceholderText("Search memories...")
        self.search_in.textChanged.connect(self.refresh)
        tl.addWidget(self.search_in)
        lay.addWidget(top)

        add_row = QHBoxLayout()
        self.cat_box = QComboBox()
        self.cat_box.addItems(["Personal", "Work", "Ideas", "Important"])
        self.mem_in = QLineEdit()
        self.mem_in.setPlaceholderText("Add encrypted memory...")
        btn_add = QPushButton("+ SAVE ENCRYPTED")
        btn_add.clicked.connect(self._add)
        btn_del = QPushButton("✕ DELETE")
        btn_del.clicked.connect(self._delete)
        add_row.addWidget(self.cat_box)
        add_row.addWidget(self.mem_in, 1)
        add_row.addWidget(btn_add)
        add_row.addWidget(btn_del)
        lay.addLayout(add_row)

        self.list_w = QListWidget()
        lay.addWidget(self.list_w, 1)
        self.refresh()

    def _add(self):
        if not self.sec.unlocked:
            QMessageBox.warning(self, "Vault Locked", "પહેલા Security & Vault માં PIN/Pattern થી Vault અનલોક કરો.")
            return
        txt = self.mem_in.text().strip()
        if not txt:
            return
        self.mem_in.clear()
        self._items.insert(0, {
            "cat": self.cat_box.currentText(),
            "text": txt,
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        })
        self.sec.save_vault_memories(self._items)
        self.refresh()

    def _delete(self):
        if not self.sec.unlocked:
            return
        row = self.list_w.currentRow()
        if 0 <= row < len(self._items):
            self._items.pop(row)
            self.sec.save_vault_memories(self._items)
            self.refresh()

    def refresh(self):
        self.list_w.clear()
        if not self.sec.unlocked:
            self.lbl_enc.setText("🔒 CHRONOS MEMORY LOCKED — Unlock in Security & Vault to read/write encrypted memories.")
            self.lbl_enc.setStyleSheet("color: #FF2E4D; font-family: 'Consolas';")
            return
        self.lbl_enc.setText("🔓 ENCRYPTED STORAGE (Fernet AES-128-CBC + HMAC-SHA256)")
        self.lbl_enc.setStyleSheet("color: #2EE6A6; font-family: 'Consolas';")
        self._items = self.sec.load_vault_memories()
        q = self.search_in.text().strip().lower()
        for it in self._items:
            line = f"[{it.get('cat','?')}] ({it.get('time','')})  {it.get('text','')}"
            if not q or q in line.lower():
                self.list_w.addItem(line)
