"""
PENTHER PC — Redesigned Pages (Part 2)
8. SecurityVaultPage
9. MemoryVaultPage
10. SmartPlannerPage
11. TasksRemindersPage
12. FileIntelligencePage
13. DesktopRemotePage
14. TelemetryPage
15. SettingsPermissionsPage
"""

import gc
import json
import os
import socket
from datetime import datetime

import psutil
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
    QProgressBar,
    QPushButton,
    QSlider,
    QTextEdit,
    QVBoxLayout,
)

from ui.penther_pc.components import (
    DashboardCard,
    PageContainer,
    SettingsPanel,
    StatCard,
    ThemeManager,
)
from ui.penther_pc.file_intel import FileIntelligenceService
from ui.penther_pc.services import DATA_DIR, PersistenceService, SecurityVaultService
from ui.penther_pc.totp_auth import generate_qr_png, reset_totp_secret


# ==============================================================================
# 8. SECURITY & VAULT
# ==============================================================================

class SecurityVaultPage(PageContainer):
    vault_state_changed = Signal()

    def __init__(self, store: PersistenceService, sec: SecurityVaultService, parent=None):
        super().__init__(
            "Security & Vault",
            "PBKDF2-HMAC-SHA256 Master PIN & Pattern lock, AES/Fernet encrypted vault, and process guard.",
            parent,
        )
        self.store = store
        self.sec = sec
        self._pat: list[str] = []

        top = DashboardCard(padding=12)
        tr = QHBoxLayout()
        self.lbl_state = QLabel()
        tr.addWidget(self.lbl_state)
        tr.addStretch()
        b_lock = QPushButton("🔒 Lock Vault")
        b_lock.clicked.connect(self._lock)
        b_scan = QPushButton("🛡 Scan Processes")
        b_scan.clicked.connect(self._scan)
        tr.addWidget(b_lock)
        tr.addWidget(b_scan)
        top.body.addLayout(tr)
        self.content.addWidget(top)

        split = QHBoxLayout()
        split.setSpacing(12)

        auth_card = DashboardCard(padding=16)
        auth_card.body.addWidget(QLabel("Master PIN & Pattern"))
        self.pin_in = QLineEdit()
        self.pin_in.setEchoMode(QLineEdit.Password)
        self.pin_in.setPlaceholderText("Enter 4+ digit PIN (0000 rejected)")
        auth_card.body.addWidget(self.pin_in)

        pr = QHBoxLayout()
        b1 = QPushButton("Set PIN")
        b1.clicked.connect(self._set_pin)
        b2 = QPushButton("Unlock with PIN")
        b2.setProperty("variant", "primary")
        b2.clicked.connect(self._verify_pin)
        pr.addWidget(b1)
        pr.addWidget(b2)
        auth_card.body.addLayout(pr)

        auth_card.body.addWidget(QLabel("3×3 Pattern Lock"))
        pg = QGridLayout()
        for i in range(1, 10):
            pb = QPushButton(str(i))
            pb.setFixedSize(46, 38)
            pb.clicked.connect(lambda _=False, n=i: self._tap_pat(n))
            pg.addWidget(pb, (i - 1) // 3, (i - 1) % 3)
        auth_card.body.addLayout(pg)

        self.lbl_pat = QLabel("Pattern: (empty)")
        auth_card.body.addWidget(self.lbl_pat)
        prow = QHBoxLayout()
        for lbl, fn in [("Set Pattern", self._set_pat), ("Unlock Pattern", self._ver_pat), ("Clear", self._clr_pat)]:
            b = QPushButton(lbl)
            b.clicked.connect(fn)
            prow.addWidget(b)
        auth_card.body.addLayout(prow)
        split.addWidget(auth_card, 1)

        audit_card = DashboardCard(padding=14)
        audit_card.body.addWidget(QLabel("Security Audit Log"))
        self.audit_list = QListWidget()
        audit_card.body.addWidget(self.audit_list, 1)
        split.addWidget(audit_card, 1)
        self.content.addLayout(split, 1)
        self.refresh()

    def _set_pin(self):
        _, msg = self.sec.set_master_pin(self.pin_in.text())
        self.pin_in.clear()
        QMessageBox.information(self, "Security", msg)
        self.refresh()
        self.vault_state_changed.emit()

    def _verify_pin(self):
        _, msg = self.sec.verify_pin(self.pin_in.text())
        self.pin_in.clear()
        QMessageBox.information(self, "Security", msg)
        self.refresh()
        self.vault_state_changed.emit()

    def _tap_pat(self, n: int):
        if str(n) not in self._pat:
            self._pat.append(str(n))
        self.lbl_pat.setText("Pattern: " + "-".join(self._pat))

    def _clr_pat(self):
        self._pat.clear()
        self.lbl_pat.setText("Pattern: (empty)")

    def _set_pat(self):
        _, msg = self.sec.set_pattern("".join(self._pat))
        self._clr_pat()
        QMessageBox.information(self, "Pattern", msg)
        self.refresh()

    def _ver_pat(self):
        _, msg = self.sec.verify_pattern("".join(self._pat))
        self._clr_pat()
        QMessageBox.information(self, "Pattern", msg)
        self.refresh()
        self.vault_state_changed.emit()

    def _lock(self):
        self.sec.lock()
        self.refresh()
        self.vault_state_changed.emit()

    def _scan(self):
        for line in self.sec.scan_startup_and_high_mem_apps():
            self.store.add_audit("PROCESS_GUARD", line)
        self.refresh()

    def refresh(self):
        t = ThemeManager.tokens()
        if self.sec.unlocked:
            self.lbl_state.setText("🔓 Vault Unlocked (Fernet AES Active)")
            self.lbl_state.setStyleSheet(f"color: {t['success']}; font-weight: 700;")
        else:
            self.lbl_state.setText(f"🔒 Vault Locked  |  Master PIN: {'Set' if self.sec.has_master_pin() else 'Not Set'}")
            self.lbl_state.setStyleSheet(f"color: {t['error']}; font-weight: 700;")
        self.audit_list.clear()
        for e in self.store.state.get("audit_log", []):
            self.audit_list.addItem(e)


# ==============================================================================
# 9. MEMORY VAULT
# ==============================================================================

class MemoryVaultPage(PageContainer):
    def __init__(self, sec: SecurityVaultService, parent=None):
        super().__init__(
            "Memory Vault",
            "User-controlled encrypted long-term memory with search, categories & export.",
            parent,
        )
        self.sec = sec
        self._items: list[dict] = []

        top = DashboardCard(padding=12)
        tr = QHBoxLayout()
        self.lbl_enc = QLabel()
        tr.addWidget(self.lbl_enc)
        tr.addStretch()
        self.search_in = QLineEdit()
        self.search_in.setPlaceholderText("Search memories...")
        self.search_in.textChanged.connect(self.refresh)
        tr.addWidget(self.search_in)
        b_exp = QPushButton("Export JSON")
        b_exp.clicked.connect(self._export)
        tr.addWidget(b_exp)
        top.body.addLayout(tr)
        self.content.addWidget(top)

        add_card = DashboardCard(padding=12)
        ar = QHBoxLayout()
        self.cat_box = QComboBox()
        self.cat_box.addItems(["Personal", "Work", "Project", "Preferences"])
        self.mem_in = QLineEdit()
        self.mem_in.setPlaceholderText("Save encrypted memory...")
        b_add = QPushButton("Save Memory")
        b_add.setProperty("variant", "primary")
        b_add.clicked.connect(self._add)
        b_del = QPushButton("Delete")
        b_del.clicked.connect(self._delete)
        ar.addWidget(self.cat_box)
        ar.addWidget(self.mem_in, 1)
        ar.addWidget(b_add)
        ar.addWidget(b_del)
        add_card.body.addLayout(ar)
        self.content.addWidget(add_card)

        self.list_w = QListWidget()
        self.content.addWidget(self.list_w, 1)
        self.refresh()

    def _add(self):
        if not self.sec.unlocked:
            QMessageBox.warning(self, "Locked", "Unlock Vault in Security & Vault first.")
            return
        txt = self.mem_in.text().strip()
        if not txt:
            return
        self.mem_in.clear()
        self._items.insert(0, {"cat": self.cat_box.currentText(), "text": txt, "time": datetime.now().strftime("%Y-%m-%d %H:%M")})
        self.sec.save_vault_memories(self._items)
        self.refresh()

    def _delete(self):
        if not self.sec.unlocked:
            return
        r = self.list_w.currentRow()
        if 0 <= r < len(self._items):
            self._items.pop(r)
            self.sec.save_vault_memories(self._items)
            self.refresh()

    def _export(self):
        if not self.sec.unlocked:
            QMessageBox.warning(self, "Locked", "Unlock Vault first to export.")
            return
        p, _ = QFileDialog.getSaveFileName(self, "Export Memories", "penther_memories.json", "JSON (*.json)")
        if p:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(self._items, f, ensure_ascii=False, indent=2)
            QMessageBox.information(self, "Exported", f"Saved to {p}")

    def refresh(self):
        t = ThemeManager.tokens()
        self.list_w.clear()
        if not self.sec.unlocked:
            self.lbl_enc.setText("🔒 Locked — Unlock in Security & Vault")
            self.lbl_enc.setStyleSheet(f"color: {t['error']}; font-weight: 700;")
            return
        self.lbl_enc.setText("🔓 Encrypted Storage Active")
        self.lbl_enc.setStyleSheet(f"color: {t['success']}; font-weight: 700;")
        self._items = self.sec.load_vault_memories()
        q = self.search_in.text().strip().lower()
        for it in self._items:
            line = f"[{it.get('cat','?')}] ({it.get('time','')})  {it.get('text','')}"
            if not q or q in line.lower():
                self.list_w.addItem(line)


# ==============================================================================
# 10. SMART PLANNER
# ==============================================================================

class SmartPlannerPage(PageContainer):
    def __init__(self, store: PersistenceService, parent=None):
        super().__init__("Smart Planner", "Calendar, daily schedule, and priority planning.", parent)
        self.store = store

        split = QHBoxLayout()
        split.setSpacing(12)
        c1 = DashboardCard(padding=12)
        self.cal = QCalendarWidget()
        self.cal.selectionChanged.connect(self._refresh)
        c1.body.addWidget(self.cal)
        split.addWidget(c1, 1)

        c2 = DashboardCard(padding=14)
        c2.body.addWidget(QLabel("Schedule for Selected Date"))
        row = QHBoxLayout()
        self.ev_in = QLineEdit()
        self.ev_in.setPlaceholderText("Event or meeting...")
        self.prio = QComboBox()
        self.prio.addItems(["HIGH", "MEDIUM", "LOW"])
        b_add = QPushButton("Schedule")
        b_add.setProperty("variant", "primary")
        b_add.clicked.connect(self._add)
        row.addWidget(self.ev_in, 1)
        row.addWidget(self.prio)
        row.addWidget(b_add)
        c2.body.addLayout(row)

        self.ev_list = QListWidget()
        c2.body.addWidget(self.ev_list, 1)
        br = QHBoxLayout()
        b_done = QPushButton("Toggle Done")
        b_done.clicked.connect(self._toggle)
        b_del = QPushButton("Delete")
        b_del.clicked.connect(self._del)
        br.addWidget(b_done)
        br.addWidget(b_del)
        c2.body.addLayout(br)
        split.addWidget(c2, 1)
        self.content.addLayout(split, 1)
        self._refresh()

    def _date(self) -> str:
        return self.cal.selectedDate().toString("yyyy-MM-dd")

    def _add(self):
        t = self.ev_in.text().strip()
        if not t:
            return
        self.ev_in.clear()
        self.store.state.setdefault("planner_events", []).append({"date": self._date(), "title": t, "priority": self.prio.currentText(), "done": False})
        self.store.save()
        self._refresh()

    def _idxs(self) -> list[int]:
        d = self._date()
        return [i for i, e in enumerate(self.store.state.get("planner_events", [])) if e.get("date") == d]

    def _toggle(self):
        idxs = self._idxs()
        r = self.ev_list.currentRow()
        if 0 <= r < len(idxs):
            ev = self.store.state["planner_events"][idxs[r]]
            ev["done"] = not ev.get("done", False)
            self.store.save()
            self._refresh()

    def _del(self):
        idxs = self._idxs()
        r = self.ev_list.currentRow()
        if 0 <= r < len(idxs):
            self.store.state["planner_events"].pop(idxs[r])
            self.store.save()
            self._refresh()

    def _refresh(self):
        self.ev_list.clear()
        d = self._date()
        for e in self.store.state.get("planner_events", []):
            if e.get("date") == d:
                self.ev_list.addItem(f"{'✓' if e.get('done') else '○'} [{e.get('priority','MEDIUM')}] {e.get('title','')}")


# ==============================================================================
# 11. TASKS & REMINDERS
# ==============================================================================

class TasksRemindersPage(PageContainer):
    def __init__(self, store: PersistenceService, notify_fn, parent=None):
        super().__init__("Tasks & Reminders", "Manage daily tasks, priorities, and completion status.", parent)
        self.store = store
        self.notify_fn = notify_fn

        top = DashboardCard(padding=12)
        row = QHBoxLayout()
        self.in_task = QLineEdit()
        self.in_task.setPlaceholderText("Add new task or reminder...")
        self.in_task.returnPressed.connect(self._add)
        self.prio = QComboBox()
        self.prio.addItems(["HIGH", "MEDIUM", "LOW"])
        b_add = QPushButton("Add Task")
        b_add.setProperty("variant", "primary")
        b_add.clicked.connect(self._add)
        row.addWidget(self.in_task, 1)
        row.addWidget(self.prio)
        row.addWidget(b_add)
        top.body.addLayout(row)
        self.content.addWidget(top)

        self.list_w = QListWidget()
        self.content.addWidget(self.list_w, 1)

        br = QHBoxLayout()
        b_done = QPushButton("Complete / Undo")
        b_done.clicked.connect(self._toggle)
        b_del = QPushButton("Delete")
        b_del.clicked.connect(self._del)
        br.addWidget(b_done)
        br.addWidget(b_del)
        self.content.addLayout(br)
        self._refresh()

    def _add(self):
        t = self.in_task.text().strip()
        if not t:
            return
        self.in_task.clear()
        self.store.state.setdefault("tasks", []).insert(0, {"title": t, "priority": self.prio.currentText(), "done": False, "created": datetime.now().strftime("%d/%m %H:%M")})
        self.store.save()
        self.notify_fn("Task Added", t)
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
            self.list_w.addItem(f"{'✓' if t.get('done') else '○'} [{t.get('priority','MEDIUM')}] {t.get('title','')} ({t.get('created','')})")


# ==============================================================================
# 12. FILE INTELLIGENCE
# ==============================================================================

class FileIntelligencePage(PageContainer):
    def __init__(self, parent=None):
        super().__init__(
            "File Intelligence",
            "Search by filename or content across PDF, DOCX, Excel & Text, summarize, and find duplicates.",
            parent,
        )
        self._folder = os.getcwd()
        self._results: list[dict] = []

        top = DashboardCard(padding=12)
        r1 = QHBoxLayout()
        self.lbl_folder = QLabel(f"Folder: {self._folder}")
        r1.addWidget(self.lbl_folder, 1)
        b_pick = QPushButton("Select Folder")
        b_pick.clicked.connect(self._pick)
        b_dups = QPushButton("Find Duplicates")
        b_dups.clicked.connect(self._dups)
        r1.addWidget(b_pick)
        r1.addWidget(b_dups)
        top.body.addLayout(r1)

        r2 = QHBoxLayout()
        self.in_q = QLineEdit()
        self.in_q.setPlaceholderText("Search filename or document content...")
        self.in_q.returnPressed.connect(self._search)
        self.chk_c = QCheckBox("Search Contents")
        self.chk_c.setChecked(True)
        b_s = QPushButton("Search")
        b_s.setProperty("variant", "primary")
        b_s.clicked.connect(self._search)
        b_o = QPushButton("Summarize File")
        b_o.clicked.connect(self._open_one)
        r2.addWidget(self.in_q, 1)
        r2.addWidget(self.chk_c)
        r2.addWidget(b_s)
        r2.addWidget(b_o)
        top.body.addLayout(r2)
        self.content.addWidget(top)

        split = QHBoxLayout()
        split.setSpacing(12)
        self.res_list = QListWidget()
        self.res_list.currentRowChanged.connect(self._show_sel)
        split.addWidget(self.res_list, 1)
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        split.addWidget(self.preview, 2)
        self.content.addLayout(split, 1)

    def _pick(self):
        d = QFileDialog.getExistingDirectory(self, "Select Folder", self._folder)
        if d:
            self._folder = d
            self.lbl_folder.setText(f"Folder: {d}")

    def _search(self):
        q = self.in_q.text().strip()
        if not q:
            return
        self._results = FileIntelligenceService.search_files(self._folder, q, self.chk_c.isChecked())
        self.res_list.clear()
        if not self._results:
            self.res_list.addItem("No matching files found.")
        for r in self._results:
            self.res_list.addItem(f"[{r['match']}] {r['name']}")

    def _show_sel(self, row: int):
        if 0 <= row < len(self._results):
            self.preview.setPlainText(FileIntelligenceService.summarize_file(self._results[row]["path"]))

    def _open_one(self):
        p, _ = QFileDialog.getOpenFileName(self, "Summarize File", self._folder, "Documents (*.pdf *.docx *.xlsx *.txt *.md *.py *.csv *.json)")
        if p:
            self.preview.setPlainText(FileIntelligenceService.summarize_file(p))

    def _dups(self):
        dups = FileIntelligenceService.find_duplicates(self._folder)
        if not dups:
            self.preview.setPlainText(f"No duplicate files found in {self._folder}.")
            return
        lines = [f"Found {len(dups)} duplicate group(s):\n"]
        for i, g in enumerate(dups[:20], 1):
            lines.append(f"Group {i}:")
            lines.extend(f"  • {p}" for p in g)
        self.preview.setPlainText("\n".join(lines))


# ==============================================================================
# 13. DESKTOP REMOTE COMMANDS (IP Hidden + Google Authenticator QR)
# ==============================================================================

class DesktopRemotePage(PageContainer):
    command_requested = Signal(str)

    def __init__(self, store: PersistenceService, parent=None):
        super().__init__(
            "Desktop Remote & Mobile Bridge",
            "Connect PENTHER Mobile securely using Port 8083 and Google Authenticator 6-digit PIN.",
            parent,
        )
        self.store = store
        self._qr_visible = False

        top = DashboardCard(padding=12)
        tr = QHBoxLayout()
        self.lbl_conn = QLabel()
        tr.addWidget(self.lbl_conn)
        tr.addStretch()
        b_chk = QPushButton("Check Port 8083")
        b_chk.clicked.connect(self._check)
        tr.addWidget(b_chk)
        top.body.addLayout(tr)
        self.content.addWidget(top)

        qr_card = DashboardCard(padding=14)
        ql = QHBoxLayout()
        info_col = QVBoxLayout()
        info_col.addWidget(QLabel("Google Authenticator Pairing (IP Hidden for Privacy)"))
        info_col.addWidget(
            QLabel(
                "• PC IP is hidden from the interface to protect against shoulder-surfing.\n"
                "• Port: 8083\n"
                "• Scan the QR code in Google Authenticator and enter the 6-digit code in Mobile PIN."
            )
        )
        br = QHBoxLayout()
        self.btn_qr = QPushButton("👁 Show Authenticator QR")
        self.btn_qr.setProperty("variant", "primary")
        self.btn_qr.clicked.connect(self._toggle_qr)
        b_rst = QPushButton("Reset QR Secret")
        b_rst.clicked.connect(self._reset_qr)
        br.addWidget(self.btn_qr)
        br.addWidget(b_rst)
        br.addStretch()
        info_col.addLayout(br)
        ql.addLayout(info_col, 2)

        self.qr_lbl = QLabel("QR Hidden")
        self.qr_lbl.setFixedSize(164, 164)
        self.qr_lbl.setAlignment(Qt.AlignCenter)
        ql.addWidget(self.qr_lbl)
        qr_card.body.addLayout(ql)
        self.content.addWidget(qr_card)

        cmd_card = DashboardCard(padding=12)
        cr = QHBoxLayout()
        self.in_cmd = QLineEdit()
        self.in_cmd.setPlaceholderText("Run remote/local command...")
        b_go = QPushButton("Execute")
        b_go.clicked.connect(self._exec)
        cr.addWidget(self.in_cmd, 1)
        cr.addWidget(b_go)
        cmd_card.body.addLayout(cr)
        self.content.addWidget(cmd_card)

        self.hist = QListWidget()
        self.content.addWidget(self.hist, 1)
        self._check()
        self._refresh()

    def _toggle_qr(self):
        self._qr_visible = not self._qr_visible
        if self._qr_visible:
            p = generate_qr_png()
            self.qr_lbl.setPixmap(QPixmap(p).scaled(156, 156, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            self.btn_qr.setText("🙈 Hide QR")
        else:
            self.qr_lbl.setPixmap(QPixmap())
            self.qr_lbl.setText("QR Hidden")
            self.btn_qr.setText("👁 Show Authenticator QR")

    def _reset_qr(self):
        if QMessageBox.question(self, "Reset QR", "Generate a new Authenticator secret?", QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            reset_totp_secret()
            if self._qr_visible:
                p = generate_qr_png()
                self.qr_lbl.setPixmap(QPixmap(p).scaled(156, 156, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _check(self):
        online = False
        try:
            with socket.create_connection(("127.0.0.1", 8083), timeout=0.4):
                online = True
        except Exception:
            pass
        t = ThemeManager.tokens()
        self.lbl_conn.setText(f"● PC IP: HIDDEN  |  Port: 8083  |  Status: {'ONLINE' if online else 'OFFLINE'}")
        self.lbl_conn.setStyleSheet(f"color: {t['success'] if online else t['warning']}; font-weight: 700;")

    def _exec(self):
        c = self.in_cmd.text().strip()
        if not c:
            return
        self.in_cmd.clear()
        self.store.state.setdefault("remote_history", []).insert(0, f"[{datetime.now().strftime('%H:%M:%S')}] {c}")
        self.store.save()
        self._refresh()
        self.command_requested.emit(c)

    def _refresh(self):
        self.hist.clear()
        for h in self.store.state.get("remote_history", []):
            self.hist.addItem(h)


# ==============================================================================
# 14. LIVE PC TELEMETRY
# ==============================================================================

class TelemetryPage(PageContainer):
    def __init__(self, parent=None):
        super().__init__("Live PC Telemetry", "Real-time CPU, RAM, Disk, Network, Battery & Top Processes.", parent)

        row = QHBoxLayout()
        row.setSpacing(12)
        self.c_cpu = StatCard("CPU", "--%", "primary")
        self.c_ram = StatCard("RAM", "--%", "success")
        self.c_disk = StatCard("Disk", "--%", "secondary")
        self.c_net = StatCard("Network", "-- MB", "warning")
        for c in (self.c_cpu, self.c_ram, self.c_disk, self.c_net):
            row.addWidget(c, 1)
        self.content.addLayout(row)

        bars = DashboardCard(padding=14)
        self.pb_cpu = QProgressBar()
        self.pb_ram = QProgressBar()
        self.pb_disk = QProgressBar()
        bars.body.addWidget(QLabel("CPU Utilization"))
        bars.body.addWidget(self.pb_cpu)
        bars.body.addWidget(QLabel("Memory Utilization"))
        bars.body.addWidget(self.pb_ram)
        bars.body.addWidget(QLabel("Disk Utilization"))
        bars.body.addWidget(self.pb_disk)
        self.content.addWidget(bars)

        procs = DashboardCard(padding=14)
        procs.body.addWidget(QLabel("Top Running Processes (by Memory)"))
        self.proc_list = QListWidget()
        procs.body.addWidget(self.proc_list, 1)
        self.content.addWidget(procs, 1)

    def update_stats(self, snap: dict, refresh_procs: bool = False):
        self.c_cpu.set_value(f"{snap['cpu']}%", f"{snap['cores']} cores")
        self.c_ram.set_value(f"{snap['ram_pct']}%", f"{snap['ram_used_gb']:.1f}/{snap['ram_total_gb']:.0f} GB")
        self.c_disk.set_value(f"{snap['disk_pct']}%", f"{snap['disk_free_gb']:.0f} GB free")
        self.c_net.set_value(f"↑{snap['net_sent_mb']:.0f}M", f"↓{snap['net_recv_mb']:.0f} MB")
        self.pb_cpu.setValue(snap["cpu"])
        self.pb_ram.setValue(snap["ram_pct"])
        self.pb_disk.setValue(snap["disk_pct"])

        if refresh_procs:
            try:
                ps = sorted(psutil.process_iter(["name", "memory_percent"]), key=lambda p: p.info.get("memory_percent") or 0.0, reverse=True)[:8]
                self.proc_list.clear()
                for p in ps:
                    self.proc_list.addItem(f"{p.info.get('name','?'):<28} RAM: {(p.info.get('memory_percent') or 0.0):.1f}%")
            except Exception:
                pass


# ==============================================================================
# 15. SETTINGS & PERMISSION MANAGER
# ==============================================================================

class SettingsPermissionsPage(PageContainer):
    theme_changed = Signal()
    avatar_toggled = Signal(bool)

    def __init__(self, store: PersistenceService, notify_fn, parent=None):
        super().__init__(
            "Settings & Permission Manager",
            "Customize Light/Dark theme, accent colors, AI Avatar, voice speed, and review hardware permissions.",
            parent,
        )
        self.store = store
        self.notify_fn = notify_fn

        # Appearance Settings
        app_card = SettingsPanel("Appearance & Theme")
        ar = QHBoxLayout()
        b_mode = QPushButton("Toggle Light / Dark Theme")
        b_mode.setProperty("variant", "primary")
        b_mode.clicked.connect(self._toggle_mode)
        ar.addWidget(b_mode)

        ar.addWidget(QLabel("Accent:"))
        self.acc_box = QComboBox()
        self.acc_box.addItems(list(ThemeManager.ACCENTS.keys()))
        self.acc_box.setCurrentText(ThemeManager.accent_name)
        self.acc_box.currentTextChanged.connect(self._change_accent)
        ar.addWidget(self.acc_box)
        ar.addStretch()
        app_card.body.addLayout(ar)
        self.content.addWidget(app_card)

        # Assistant & System Controls
        sys_card = SettingsPanel("Assistant Controls & RAM Safety")
        self.chk_avatar = QCheckBox("Enable Floating AI Character (over all Windows apps)")
        self.chk_avatar.toggled.connect(self.avatar_toggled.emit)
        self.chk_notify = QCheckBox("Enable Smart Notifications")
        self.chk_notify.setChecked(bool(self.store.state.get("smart_notify", True)))
        self.chk_notify.toggled.connect(lambda v: self._save("smart_notify", v))
        sys_card.body.addWidget(self.chk_avatar)
        sys_card.body.addWidget(self.chk_notify)

        sr = QHBoxLayout()
        sr.addWidget(QLabel("Voice Speed:"))
        sl = QSlider(Qt.Horizontal)
        sl.setRange(6, 16)
        sl.setValue(int(float(self.store.state.get("voice_speed", 1.0)) * 10))
        sl.valueChanged.connect(lambda v: self._save("voice_speed", v / 10.0))
        sr.addWidget(sl)
        b_ram = QPushButton("Safe RAM Optimize")
        b_ram.clicked.connect(lambda: (gc.collect(), self.notify_fn("RAM Guard", "Memory optimized safely.")))
        sr.addWidget(b_ram)
        sys_card.body.addLayout(sr)
        self.content.addWidget(sys_card)

        # Permission Manager
        perm_card = SettingsPanel("Permission Manager")
        self.perm_list = QListWidget()
        self._refresh_perms()
        perm_card.body.addWidget(self.perm_list)
        b_ref = QPushButton("Refresh Permissions")
        b_ref.clicked.connect(self._refresh_perms)
        perm_card.body.addWidget(b_ref)
        self.content.addWidget(perm_card)

    def _toggle_mode(self):
        ThemeManager.mode = "LIGHT" if ThemeManager.mode == "DARK" else "DARK"
        self.store.state["ui_mode"] = ThemeManager.mode
        self.store.save()
        self.theme_changed.emit()

    def _change_accent(self, name: str):
        ThemeManager.accent_name = name
        self.store.state["ui_accent"] = name
        self.store.save()
        self.theme_changed.emit()

    def _save(self, k: str, v):
        self.store.state[k] = v
        self.store.save()

    def _refresh_perms(self):
        self.perm_list.clear()
        cam = "Unavailable"
        try:
            import cv2
            c = cv2.VideoCapture(0)
            cam = "Granted / Available" if c.isOpened() else "Denied / No Webcam"
            c.release()
        except Exception:
            pass
        mic = "Available"
        try:
            import speech_recognition as sr
            if not sr.Microphone.list_microphone_names():
                mic = "No Microphone"
        except Exception:
            mic = "Unavailable"

        for n, st, d in [
            ("Camera", cam, "Opt-in only for Vision & Gesture AI"),
            ("Microphone", mic, "Used when speaking to Neural Voice AI"),
            ("Screen Capture", "Granted", "Screenshot only on explicit request"),
            ("File Access", "Granted", f"Local storage at {DATA_DIR}"),
            ("Remote Bridge", "Protected", "Port 8083 + Google Authenticator 6-digit PIN"),
        ]:
            self.perm_list.addItem(f"{n:<18} [{st}] — {d}")
