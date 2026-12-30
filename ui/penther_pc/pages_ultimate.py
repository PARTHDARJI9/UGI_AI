"""
PENTHER PC — Gesture & Hybrid Control Center + File Intelligence Pages
"""

import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSlider,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ui.penther_pc.file_intel import FileIntelligenceService
from ui.penther_pc.gesture_engine import GestureEngine
from ui.penther_pc.theme import HudPanel


class GestureControlPage(QWidget):
    hybrid_voice_requested = Signal()

    def __init__(self, engine: GestureEngine, parent=None):
        super().__init__(parent)
        self.engine = engine
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        top = HudPanel(cut_size=8)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(12, 8, 12, 8)
        self.lbl_status = QLabel("● GESTURE AI: STOPPED")
        self.lbl_status.setStyleSheet("color: #FFB020; font-family: 'Consolas'; font-weight: bold;")
        tl.addWidget(self.lbl_status)
        self.lbl_gesture = QLabel("GESTURE: NONE")
        self.lbl_gesture.setStyleSheet("color: #5EEBFF; font-family: 'Consolas'; font-weight: bold; padding-left: 12px;")
        tl.addWidget(self.lbl_gesture)
        tl.addStretch()

        self.btn_start = QPushButton("🖐 START GESTURE AI")
        self.btn_start.clicked.connect(self._toggle_start)
        tl.addWidget(self.btn_start)

        self.btn_pause = QPushButton("⏸ PAUSE")
        self.btn_pause.clicked.connect(self._toggle_pause)
        tl.addWidget(self.btn_pause)

        btn_hybrid = QPushButton("🎙 HYBRID VOICE+GESTURE")
        btn_hybrid.clicked.connect(self.hybrid_voice_requested.emit)
        tl.addWidget(btn_hybrid)
        lay.addWidget(top)

        body = QHBoxLayout()
        cam_panel = HudPanel(cut_size=10)
        cl = QVBoxLayout(cam_panel)
        cl.setContentsMargins(10, 10, 10, 10)
        self.preview = QLabel("GESTURE CAMERA STANDBY\n\nClick 'START GESTURE AI' to enable hand tracking.")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(400, 280)
        self.preview.setStyleSheet("color: #6B7C8F; font-family: 'Consolas';")
        cl.addWidget(self.preview, 1)
        body.addWidget(cam_panel, 3)

        ctrl_panel = HudPanel("#2EE6A6", cut_size=10)
        rl = QVBoxLayout(ctrl_panel)
        rl.setContentsMargins(12, 12, 12, 12)
        rl.addWidget(QLabel("GESTURE GUIDE & TUNING"))
        guide = QLabel(
            "• ☝ Index Finger Up -> Move Cursor\n"
            "• 🤏 Thumb + Index Pinch -> Left Click\n"
            "• ✌ 2 Fingers Up -> Scroll Up/Down\n"
            "• ✊ Closed Fist -> Drag & Drop\n"
            "• 🖐 Open Palm -> Pause Tracking\n"
            "• 🤟 3 Fingers -> Volume Up\n\n"
            "HYBRID VOICE+GESTURE:\n"
            "• Move cursor with hand + say 'click here'\n"
            "• Say 'stop gesture control' anytime"
        )
        guide.setStyleSheet("color: #B4CCE0; font-size: 12px;")
        guide.setWordWrap(True)
        rl.addWidget(guide)

        rl.addWidget(QLabel("Cursor Sensitivity:"))
        sl_sens = QSlider(Qt.Horizontal)
        sl_sens.setRange(6, 25)
        sl_sens.setValue(14)
        sl_sens.valueChanged.connect(lambda v: setattr(self.engine, "sensitivity", v / 10.0))
        rl.addWidget(sl_sens)

        rl.addWidget(QLabel("Pinch Click Threshold:"))
        sl_pinch = QSlider(Qt.Horizontal)
        sl_pinch.setRange(25, 80)
        sl_pinch.setValue(45)
        sl_pinch.valueChanged.connect(lambda v: setattr(self.engine, "pinch_threshold", v / 1000.0))
        rl.addWidget(sl_pinch)
        rl.addStretch()
        body.addWidget(ctrl_panel, 2)
        lay.addLayout(body, 1)

        self.engine.frame_ready.connect(self._on_frame)
        self.engine.gesture_changed.connect(lambda g: self.lbl_gesture.setText(f"GESTURE: {g}"))
        self.engine.status_changed.connect(lambda s: self.lbl_status.setText(f"● GESTURE AI: {s}"))

    def _toggle_start(self):
        if self.engine.active:
            self.engine.stop()
            self.btn_start.setText("🖐 START GESTURE AI")
            self.preview.setPixmap(QPixmap())
            self.preview.setText("GESTURE AI STOPPED")
        else:
            ok, msg = self.engine.start()
            if ok:
                self.btn_start.setText("⏹ STOP GESTURE AI")
            else:
                QMessageBox.warning(self, "Gesture AI", msg)

    def _toggle_pause(self):
        if not self.engine.active:
            return
        self.engine.set_paused(not self.engine.paused)
        self.btn_pause.setText("▶ RESUME" if self.engine.paused else "⏸ PAUSE")

    def _on_frame(self, qimg: QImage):
        if not self.isVisible():
            return
        pix = QPixmap.fromImage(qimg).scaled(
            self.preview.width() - 8, self.preview.height() - 8, Qt.KeepAspectRatio
        )
        self.preview.setPixmap(pix)


class FileIntelligencePage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._folder = os.getcwd()
        self._results: list[dict] = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        top = HudPanel(cut_size=8)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(12, 8, 12, 8)
        self.lbl_folder = QLabel(f"Folder: {self._folder}")
        tl.addWidget(self.lbl_folder, 1)
        b_pick = QPushButton("📁 SELECT FOLDER")
        b_pick.clicked.connect(self._pick_folder)
        b_dups = QPushButton("🔍 FIND DUPLICATES")
        b_dups.clicked.connect(self._find_duplicates)
        tl.addWidget(b_pick)
        tl.addWidget(b_dups)
        lay.addWidget(top)

        s_row = QHBoxLayout()
        self.in_query = QLineEdit()
        self.in_query.setPlaceholderText("Search by filename or inside PDF / DOCX / Excel / Text...")
        self.in_query.returnPressed.connect(self._search)
        self.chk_content = QCheckBox("Search File Contents")
        self.chk_content.setChecked(True)
        b_search = QPushButton("🔎 SEARCH")
        b_search.clicked.connect(self._search)
        b_open = QPushButton("📄 ANALYZE FILE")
        b_open.clicked.connect(self._analyze_single_file)
        s_row.addWidget(self.in_query, 1)
        s_row.addWidget(self.chk_content)
        s_row.addWidget(b_search)
        s_row.addWidget(b_open)
        lay.addLayout(s_row)

        body = QHBoxLayout()
        self.res_list = QListWidget()
        self.res_list.currentRowChanged.connect(self._preview_selected)
        body.addWidget(self.res_list, 1)

        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setStyleSheet(
            "background-color: #080D16; color: #EAF6FF; border: 1px solid #1B2B3C; padding: 10px;"
        )
        body.addWidget(self.preview, 2)
        lay.addLayout(body, 1)

    def _pick_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Select Folder", self._folder)
        if d:
            self._folder = d
            self.lbl_folder.setText(f"Folder: {d}")

    def _search(self):
        q = self.in_query.text().strip()
        if not q:
            return
        self._results = FileIntelligenceService.search_files(
            self._folder, q, search_content=self.chk_content.isChecked()
        )
        self.res_list.clear()
        if not self._results:
            self.res_list.addItem("No matching files found.")
        for r in self._results:
            self.res_list.addItem(f"[{r['match']}] {r['name']} — {r['path']}")

    def _preview_selected(self, row: int):
        if 0 <= row < len(self._results):
            p = self._results[row]["path"]
            self.preview.setPlainText(FileIntelligenceService.summarize_file(p))

    def _analyze_single_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Analyze File", self._folder, "Documents (*.pdf *.docx *.xlsx *.txt *.md *.py *.csv *.json)"
        )
        if path:
            self.preview.setPlainText(FileIntelligenceService.summarize_file(path))

    def _find_duplicates(self):
        dups = FileIntelligenceService.find_duplicates(self._folder)
        if not dups:
            self.preview.setPlainText(f"No duplicate files found in {self._folder}.")
            return
        lines = [f"Found {len(dups)} duplicate file group(s) (Read-only report):\n"]
        for i, grp in enumerate(dups[:20], 1):
            lines.append(f"Group {i}:")
            for p in grp:
                lines.append(f"  • {p}")
        self.preview.setPlainText("\n".join(lines))
