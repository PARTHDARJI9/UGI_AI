"""
PENTHER PC Modules 8 to 14:
8. SmartPlannerPage
9. TasksRemindersPage
10. KnowledgeDocsPage
11. RemoteCommandsPage
12. ThemeTunerPage
13. PermissionManagerPage
14. SettingsPage
"""

import gc
import os
import socket
from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCalendarWidget,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGridLayout,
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

from ui.penther_pc.services import (
    DATA_DIR,
    PersistenceService,
    SystemTelemetryService,
    WindowsControlService,
)
from ui.penther_pc.theme import HudPanel, UgiTheme
from ui.penther_pc.totp_auth import generate_qr_png, reset_totp_secret


# ==============================================================================
# 8. SMART PLANNER
# ==============================================================================

class SmartPlannerPage(QWidget):
    def __init__(self, store: PersistenceService, parent=None):
        super().__init__(parent)
        self.store = store
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        cal_panel = HudPanel(cut_size=10)
        cl = QVBoxLayout(cal_panel)
        cl.setContentsMargins(10, 10, 10, 10)
        self.cal = QCalendarWidget()
        self.cal.selectionChanged.connect(self._refresh)
        cl.addWidget(self.cal)
        lay.addWidget(cal_panel, 1)

        ev_panel = HudPanel(cut_size=10)
        el = QVBoxLayout(ev_panel)
        el.setContentsMargins(12, 10, 12, 10)
        el.addWidget(QLabel("DAILY PLANNER & SCHEDULE"))

        row = QHBoxLayout()
        self.ev_in = QLineEdit()
        self.ev_in.setPlaceholderText("Schedule event / meeting...")
        self.prio_box = QComboBox()
        self.prio_box.addItems(["HIGH", "MEDIUM", "LOW"])
        b_add = QPushButton("+ SCHEDULE")
        b_add.clicked.connect(self._add_event)
        row.addWidget(self.ev_in, 1)
        row.addWidget(self.prio_box)
        row.addWidget(b_add)
        el.addLayout(row)

        self.ev_list = QListWidget()
        el.addWidget(self.ev_list, 1)

        b_row = QHBoxLayout()
        b_done = QPushButton("✓ TOGGLE DONE")
        b_done.clicked.connect(self._toggle_done)
        b_del = QPushButton("✕ DELETE")
        b_del.clicked.connect(self._del)
        b_row.addWidget(b_done)
        b_row.addWidget(b_del)
        el.addLayout(b_row)
        lay.addWidget(ev_panel, 1)
        self._refresh()

    def _sel_date(self) -> str:
        return self.cal.selectedDate().toString("yyyy-MM-dd")

    def _add_event(self):
        t = self.ev_in.text().strip()
        if not t:
            return
        self.ev_in.clear()
        self.store.state.setdefault("planner_events", []).append({
            "date": self._sel_date(),
            "title": t,
            "priority": self.prio_box.currentText(),
            "done": False,
        })
        self.store.save()
        self._refresh()

    def _filtered_indices(self) -> list[int]:
        d = self._sel_date()
        return [i for i, e in enumerate(self.store.state.get("planner_events", [])) if e.get("date") == d]

    def _toggle_done(self):
        idxs = self._filtered_indices()
        r = self.ev_list.currentRow()
        if 0 <= r < len(idxs):
            ev = self.store.state["planner_events"][idxs[r]]
            ev["done"] = not ev.get("done", False)
            self.store.save()
            self._refresh()

    def _del(self):
        idxs = self._filtered_indices()
        r = self.ev_list.currentRow()
        if 0 <= r < len(idxs):
            self.store.state["planner_events"].pop(idxs[r])
            self.store.save()
            self._refresh()

    def _refresh(self):
        self.ev_list.clear()
        d = self._sel_date()
        for e in self.store.state.get("planner_events", []):
            if e.get("date") == d:
                mark = "✓" if e.get("done") else "○"
                self.ev_list.addItem(f"{mark} [{e.get('priority','MEDIUM')}] {e.get('title','')}")


# ==============================================================================
# 9. TASKS & REMINDERS
# ==============================================================================

class TasksRemindersPage(QWidget):
    def __init__(self, store: PersistenceService, notify_fn, parent=None):
        super().__init__(parent)
        self.store = store
        self.notify_fn = notify_fn
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        top = HudPanel(cut_size=8)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(12, 8, 12, 8)
        self.in_task = QLineEdit()
        self.in_task.setPlaceholderText("Add task or reminder...")
        self.in_task.returnPressed.connect(self._add)
        self.prio = QComboBox()
        self.prio.addItems(["HIGH", "MEDIUM", "LOW"])
        b_add = QPushButton("+ ADD TASK")
        b_add.clicked.connect(self._add)
        tl.addWidget(self.in_task, 1)
        tl.addWidget(self.prio)
        tl.addWidget(b_add)
        lay.addWidget(top)

        self.list_w = QListWidget()
        lay.addWidget(self.list_w, 1)

        row = QHBoxLayout()
        b_done = QPushButton("✓ COMPLETE / UNDO")
        b_done.clicked.connect(self._toggle)
        b_del = QPushButton("✕ DELETE")
        b_del.clicked.connect(self._del)
        row.addWidget(b_done)
        row.addWidget(b_del)
        lay.addLayout(row)
        self._refresh()

    def _add(self):
        t = self.in_task.text().strip()
        if not t:
            return
        self.in_task.clear()
        self.store.state.setdefault("tasks", []).insert(0, {
            "title": t,
            "priority": self.prio.currentText(),
            "done": False,
            "created": datetime.now().strftime("%d/%m %H:%M"),
        })
        self.store.save()
        self.notify_fn("TASK ADDED", t)
        self._refresh()

    def _toggle(self):
        r = self.list_w.currentRow()
        tasks = self.store.state.get("tasks", [])
        if 0 <= r < len(tasks):
            tasks[r]["done"] = not tasks[r].get("done", False)
            self.store.save()
            self._refresh()

    def _del(self):
        r = self.list_w.currentRow()
        tasks = self.store.state.get("tasks", [])
        if 0 <= r < len(tasks):
            tasks.pop(r)
            self.store.save()
            self._refresh()

    def _refresh(self):
        self.list_w.clear()
        for t in self.store.state.get("tasks", []):
            mark = "✓" if t.get("done") else "○"
            self.list_w.addItem(f"{mark} [{t.get('priority','MEDIUM')}] {t.get('title','')}  ({t.get('created','')})")


# ==============================================================================
# 10. KNOWLEDGE & DOCS
# ==============================================================================

class KnowledgeDocsPage(QWidget):
    def __init__(self, store: PersistenceService, parent=None):
        super().__init__(parent)
        self.store = store
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        top = HudPanel(cut_size=8)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(12, 8, 12, 8)
        b_up = QPushButton("📄 UPLOAD TEXT / DOC")
        b_up.clicked.connect(self._upload)
        self.search_in = QLineEdit()
        self.search_in.setPlaceholderText("Search knowledge base...")
        self.search_in.textChanged.connect(self._refresh)
        b_del = QPushButton("✕ DELETE")
        b_del.clicked.connect(self._del)
        tl.addWidget(b_up)
        tl.addWidget(self.search_in, 1)
        tl.addWidget(b_del)
        lay.addWidget(top)

        body = QHBoxLayout()
        self.doc_list = QListWidget()
        self.doc_list.currentRowChanged.connect(self._show_doc)
        body.addWidget(self.doc_list, 1)

        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setStyleSheet(
            "background-color: #080D16; color: #EAF6FF; border: 1px solid #1B2B3C; padding: 10px;"
        )
        body.addWidget(self.preview, 2)
        lay.addLayout(body, 1)
        self._refresh()

    def _upload(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Upload Document", "", "Text / Code (*.txt *.md *.json *.py *.csv *.log)"
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read(25000)
            lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
            summary = " | ".join(lines[:4])[:280]
            self.store.state.setdefault("knowledge_docs", []).insert(0, {
                "name": os.path.basename(path),
                "summary": summary or "(empty file)",
                "content": content,
            })
            self.store.save()
            self._refresh()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Could not read file: {e}")

    def _show_doc(self, row: int):
        docs = self._filtered_docs()
        if 0 <= row < len(docs):
            d = docs[row]
            self.preview.setPlainText(
                f"DOCUMENT: {d['name']}\nSUMMARY: {d['summary']}\n\n--- CONTENT ---\n{d['content']}"
            )

    def _del(self):
        r = self.doc_list.currentRow()
        docs = self.store.state.get("knowledge_docs", [])
        if 0 <= r < len(docs):
            docs.pop(r)
            self.store.save()
            self.preview.clear()
            self._refresh()

    def _filtered_docs(self) -> list[dict]:
        q = self.search_in.text().strip().lower()
        docs = self.store.state.get("knowledge_docs", [])
        if not q:
            return docs
        return [d for d in docs if q in d.get("name", "").lower() or q in d.get("content", "").lower()]

    def _refresh(self):
        self.doc_list.clear()
        for d in self._filtered_docs():
            self.doc_list.addItem(f"📄 {d['name']}")


# ==============================================================================
# 11. DESKTOP REMOTE COMMANDS
# ==============================================================================

class RemoteCommandsPage(QWidget):
    command_requested = Signal(str)

    def __init__(self, store: PersistenceService, parent=None):
        super().__init__(parent)
        self.store = store
        self._qr_visible = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        top = HudPanel(cut_size=8)
        tl = QHBoxLayout(top)
        tl.setContentsMargins(12, 8, 12, 8)
        self.lbl_conn = QLabel()
        tl.addWidget(self.lbl_conn)
        tl.addStretch()
        b_chk = QPushButton("🔄 CHECK PORT 8083")
        b_chk.clicked.connect(self._check_server)
        tl.addWidget(b_chk)
        lay.addWidget(top)

        # Google Authenticator TOTP QR Panel (IP Hidden for Privacy)
        qr_panel = HudPanel("#2EE6A6", cut_size=10)
        ql = QHBoxLayout(qr_panel)
        ql.setContentsMargins(12, 10, 12, 10)

        qr_info = QVBoxLayout()
        qr_title = QLabel("GOOGLE AUTHENTICATOR (6-DIGIT PIN)  •  IP: HIDDEN")
        qr_title.setStyleSheet("color: #2EE6A6; font-family: 'Consolas'; font-weight: bold; font-size: 12.5px;")
        qr_info.addWidget(qr_title)
        qr_desc = QLabel(
            "• સુરક્ષા માટે PC નો IP Address સ્ક્રીન પરથી છુપાવેલ છે (હેકર IP જોઈ શકશે નહીં).\n"
            "• Connection Port: 8083\n"
            "• જમણી બાજુ 'SHOW QR' દબાવી Google Authenticator માં સ્કેન કરો — દર 30 સેકન્ડે મળતો 6-આંકડાનો કોડ PIN તરીકે નાખો!"
        )
        qr_desc.setWordWrap(True)
        qr_desc.setStyleSheet("color: #B4CCE0; font-size: 12px;")
        qr_info.addWidget(qr_desc)

        btn_row = QHBoxLayout()
        self.btn_toggle_qr = QPushButton("👁 SHOW AUTHENTICATOR QR")
        self.btn_toggle_qr.clicked.connect(self._toggle_qr)
        btn_reset_qr = QPushButton("🔄 RESET QR SECRET")
        btn_reset_qr.clicked.connect(self._reset_qr)
        btn_row.addWidget(self.btn_toggle_qr)
        btn_row.addWidget(btn_reset_qr)
        btn_row.addStretch()
        qr_info.addLayout(btn_row)
        ql.addLayout(qr_info, 2)

        self.qr_img_lbl = QLabel("QR HIDDEN\n(Click SHOW QR)")
        self.qr_img_lbl.setFixedSize(170, 170)
        self.qr_img_lbl.setAlignment(Qt.AlignCenter)
        self.qr_img_lbl.setStyleSheet("border: 1px dashed #2EE6A6; color: #6B7C8F; font-family: 'Consolas';")
        ql.addWidget(self.qr_img_lbl)
        lay.addWidget(qr_panel)

        cmd_row = QHBoxLayout()
        self.in_cmd = QLineEdit()
        self.in_cmd.setPlaceholderText("Execute authenticated local/remote command (e.g. open chrome, take screenshot)...")
        b_exec = QPushButton("EXECUTE")
        b_exec.clicked.connect(self._exec)
        cmd_row.addWidget(self.in_cmd, 1)
        cmd_row.addWidget(b_exec)
        lay.addLayout(cmd_row)

        self.hist = QListWidget()
        lay.addWidget(self.hist, 1)
        self._check_server()
        self._refresh_hist()

    def _toggle_qr(self):
        self._qr_visible = not self._qr_visible
        if self._qr_visible:
            path = generate_qr_png()
            self.qr_img_lbl.setPixmap(QPixmap(path).scaled(162, 162, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.btn_toggle_qr.setText("🙈 HIDE QR")
        else:
            self.qr_img_lbl.setPixmap(QPixmap())
            self.qr_img_lbl.setText("QR HIDDEN\n(Click SHOW QR)")
            self.btn_toggle_qr.setText("👁 SHOW AUTHENTICATOR QR")

    def _reset_qr(self):
        ans = QMessageBox.question(
            self, "Reset Authenticator", "નવો Google Authenticator QR કોડ બનાવવો છે? (જૂનો કોડ બંધ થશે)",
            QMessageBox.Yes | QMessageBox.No,
        )
        if ans == QMessageBox.Yes:
            reset_totp_secret()
            if self._qr_visible:
                path = generate_qr_png()
                self.qr_img_lbl.setPixmap(QPixmap(path).scaled(162, 162, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            QMessageBox.information(self, "Authenticator Reset", "નવો QR કોડ બની ગયો છે — Google Authenticator માં ફરી સ્કેન કરો.")

    def _check_server(self):
        online = False
        try:
            with socket.create_connection(("127.0.0.1", 8083), timeout=0.4):
                online = True
        except Exception:
            online = False
        status = "ONLINE (Port 8083)" if online else "OFFLINE (Start mobile/server.py)"
        self.lbl_conn.setText(f"● PC IP: HIDDEN (Protected)  |  PORT: 8083  |  BRIDGE: {status}")
        self.lbl_conn.setStyleSheet(
            f"color: {'#2EE6A6' if online else '#FFB020'}; font-family: 'Consolas'; font-weight: bold;"
        )

    def _exec(self):
        txt = self.in_cmd.text().strip()
        if not txt:
            return
        self.in_cmd.clear()
        self.store.state.setdefault("remote_history", []).insert(
            0, f"[{datetime.now().strftime('%H:%M:%S')}] {txt}"
        )
        self.store.save()
        self._refresh_hist()
        self.command_requested.emit(txt)

    def _refresh_hist(self):
        self.hist.clear()
        for h in self.store.state.get("remote_history", []):
            self.hist.addItem(h)


# ==============================================================================
# 12. HUD THEME & VOICE TUNER
# ==============================================================================

class ThemeTunerPage(QWidget):
    theme_changed = Signal(str)
    avatar_toggled = Signal(bool)
    notify_toggled = Signal(bool)

    def __init__(self, store: PersistenceService, parent=None):
        super().__init__(parent)
        self.store = store
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        t_panel = HudPanel(cut_size=10)
        tl = QVBoxLayout(t_panel)
        tl.setContentsMargins(14, 12, 14, 12)
        tl.addWidget(QLabel("SELECT PENTHER HUD THEME"))
        grid = QGridLayout()
        for i, (name, hex_col) in enumerate(UgiTheme.PRESETS.items()):
            b = QPushButton(name)
            b.setMinimumHeight(40)
            b.setStyleSheet(f"color: {hex_col}; border: 1px solid {hex_col};")
            b.clicked.connect(lambda _=False, n=name: self._pick_theme(n))
            grid.addWidget(b, 0, i)
        tl.addLayout(grid)
        lay.addWidget(t_panel)

        c_panel = HudPanel(cut_size=10)
        cl = QVBoxLayout(c_panel)
        cl.setContentsMargins(14, 12, 14, 12)
        self.chk_avatar = QCheckBox("Floating AI Avatar ON/OFF")
        self.chk_avatar.toggled.connect(self.avatar_toggled.emit)
        self.chk_hey = QCheckBox("Hey PENTHER Wake Mode ON/OFF")
        self.chk_hey.setChecked(bool(self.store.state.get("hey_penther", False)))
        self.chk_hey.toggled.connect(lambda v: self._save("hey_penther", v))
        self.chk_screen = QCheckBox("Screen AI Guidance ON/OFF")
        self.chk_screen.setChecked(bool(self.store.state.get("screen_ai", True)))
        self.chk_screen.toggled.connect(lambda v: self._save("screen_ai", v))
        self.chk_notify = QCheckBox("Smart Notifications ON/OFF")
        self.chk_notify.setChecked(bool(self.store.state.get("smart_notify", True)))
        self.chk_notify.toggled.connect(self.notify_toggled.emit)
        self.chk_anim = QCheckBox("HUD Animations Enabled")
        self.chk_anim.setChecked(bool(self.store.state.get("animations", True)))
        self.chk_anim.toggled.connect(self._toggle_anim)

        for w in [self.chk_avatar, self.chk_hey, self.chk_screen, self.chk_notify, self.chk_anim]:
            cl.addWidget(w)

        s_row = QHBoxLayout()
        s_row.addWidget(QLabel("Voice Speed:"))
        sl = QSlider(Qt.Horizontal)
        sl.setRange(6, 16)
        sl.setValue(int(float(self.store.state.get("voice_speed", 1.0)) * 10))
        sl.valueChanged.connect(lambda v: self._save("voice_speed", v / 10.0))
        s_row.addWidget(sl)
        cl.addLayout(s_row)
        lay.addWidget(c_panel)
        lay.addStretch()

    def _pick_theme(self, name: str):
        self._save("theme", name)
        self.theme_changed.emit(name)

    def _toggle_anim(self, on: bool):
        UgiTheme.animations_enabled = on
        self._save("animations", on)

    def _save(self, k: str, v):
        self.store.state[k] = v
        self.store.save()


# ==============================================================================
# 13. PERMISSION MANAGER
# ==============================================================================

class PermissionManagerPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        top = QHBoxLayout()
        top.addWidget(QLabel("WINDOWS PERMISSION & HARDWARE ACCESS STATUS"))
        top.addStretch()
        b_ref = QPushButton("🔄 REFRESH")
        b_ref.clicked.connect(self.refresh)
        top.addWidget(b_ref)
        lay.addLayout(top)

        self.list_w = QListWidget()
        lay.addWidget(self.list_w, 1)
        self.refresh()

    def refresh(self):
        self.list_w.clear()
        # Camera check
        cam_status = "UNAVAILABLE"
        try:
            import cv2
            c = cv2.VideoCapture(0)
            cam_status = "GRANTED / AVAILABLE" if c.isOpened() else "DENIED / NO WEBCAM"
            c.release()
        except Exception:
            pass
        # Mic check
        mic_status = "GRANTED / AVAILABLE"
        try:
            import speech_recognition as sr
            mics = sr.Microphone.list_microphone_names()
            if not mics:
                mic_status = "UNAVAILABLE (No Microphone)"
        except Exception:
            mic_status = "DENIED / UNAVAILABLE"

        items = [
            ("📷 Camera Access", cam_status, "Used only when you click START CAMERA in Vision Center."),
            ("🎙 Microphone Access", mic_status, "Used for Gujarati/English/Hindi voice commands."),
            ("👁 Screen Understanding (Win32)", "GRANTED", "Reads active foreground window title only when asked."),
            ("📸 Screen Capture (PIL)", "GRANTED", "Captures screenshot only when you trigger Take Screenshot."),
            ("📁 File Access (~/.penther_pc)", "GRANTED", "Stores encrypted vault, notes, tasks, and docs locally."),
            ("🔔 Desktop Notifications", "GRANTED", "Displays non-intrusive Smart Notify banners during work."),
        ]
        for name, st, desc in items:
            self.list_w.addItem(f"{name:<32} [{st}] — {desc}")


# ==============================================================================
# 14. SETTINGS
# ==============================================================================

class SettingsPage(QWidget):
    def __init__(self, store: PersistenceService, notify_fn, parent=None):
        super().__init__(parent)
        self.store = store
        self.notify_fn = notify_fn
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 8)
        lay.setSpacing(10)

        p = HudPanel(cut_size=10)
        pl = QVBoxLayout(p)
        pl.setContentsMargins(14, 12, 14, 12)
        pl.addWidget(QLabel("PENTHER PC SETTINGS & SYSTEM SAFETY"))
        pl.addWidget(QLabel(f"Local Data Directory: {DATA_DIR}"))
        pl.addWidget(QLabel("RAM & System Safety: No destructive OS edits; timers pause when hidden."))

        b_ram = QPushButton("🛡 SAFE RAM OPTIMIZE (GC + CACHE TRIM)")
        b_ram.clicked.connect(self._optimize_ram)
        pl.addWidget(b_ram)

        b_clear = QPushButton("🗑 CLEAR RECENT ACTIVITY HISTORY")
        b_clear.clicked.connect(self._clear_acts)
        pl.addWidget(b_clear)
        lay.addWidget(p)
        lay.addStretch()

    def _optimize_ram(self):
        gc.collect()
        self.notify_fn("🛡 RAM GUARD", "Memory optimized safely without affecting other apps.")

    def _clear_acts(self):
        ans = QMessageBox.question(self, "Confirm", "Clear recent activity log?", QMessageBox.Yes | QMessageBox.No)
        if ans == QMessageBox.Yes:
            self.store.state["recent_activities"] = []
            self.store.save()
            self.notify_fn("SETTINGS", "Activity log cleared.")
