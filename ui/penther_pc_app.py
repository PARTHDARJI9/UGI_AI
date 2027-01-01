"""
PENTHER PC — Full-Window Web UI Shell (penther_ui/index.html via QWebEngineView + QWebChannel)
Preserves all Python backend services (AiBrain, Ollama, Voice, Vision, Gesture,
8-Agent Specialists, Security Vault, Remote Tunnel, File Intel, Telemetry).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

_APP_T0 = time.perf_counter()

ROOT_DIR = str(Path(__file__).resolve().parents[1])
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import psutil
from PySide6.QtCore import QEvent, QFile, QIODevice, QTimer, QUrl
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMainWindow, QMenu, QSystemTrayIcon

from core.pipeline.chat_pipeline import CoreChatPipeline
from logs.logger import logger
from ui.penther_pc.services import (
    PersistenceService,
    SecurityVaultService,
    SpecialistAgentsService,
    VoiceService,
)
from ui.penther_pc.theme import resource_path
from ui.penther_pc.web_bridge import PentherBridge, collect_psutil_stats


def _penther_ui_index() -> Path:
    base = Path(getattr(sys, "_MEIPASS", ROOT_DIR))
    cand = base / "penther_ui" / "index.html"
    if cand.is_file():
        return cand
    return Path(ROOT_DIR) / "penther_ui" / "index.html"


class PentherWebPage(QWebEnginePage):
    """Grants camera and microphone permissions to penther_ui."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.featurePermissionRequested.connect(self._on_permission)

    def _on_permission(self, origin: QUrl, feature: QWebEnginePage.Feature):
        if feature in (
            QWebEnginePage.Feature.MediaAudioCapture,
            QWebEnginePage.Feature.MediaVideoCapture,
            QWebEnginePage.Feature.MediaAudioVideoCapture,
            QWebEnginePage.Feature.Geolocation,
        ):
            self.setFeaturePermission(
                origin, feature, QWebEnginePage.PermissionPolicy.PermissionGrantedByUser
            )


class PentherPcWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PENTHER")
        self.resize(1366, 768)
        self.setMinimumSize(1040, 660)

        icon_ico = resource_path("assets/penther_logo.ico")
        if os.path.exists(icon_ico):
            self.setWindowIcon(QIcon(icon_ico))

        self.store = PersistenceService()
        self.security = SecurityVaultService(self.store)
        self.voice = VoiceService(self.store)
        self.voice.tts_enabled = True  # Always speak replies in female voice via Python VoiceService
        self.brain = CoreChatPipeline()
        self.agents = SpecialistAgentsService(self.brain, self.security)
        self.gesture_engine = None  # Lazy-loaded only when Gesture AI is started

        self.bridge = PentherBridge(
            self.store,
            self.brain,
            self.voice,
            self.security,
            self.agents,
            None,
            self,
        )
        self._anim_paused = False
        self._idle_anim_timer = QTimer(self)
        self._idle_anim_timer.setInterval(45000)
        self._idle_anim_timer.timeout.connect(lambda: self._set_animations_paused(True))
        self._idle_anim_timer.start()

        self.view = QWebEngineView(self)
        self.web_page = PentherWebPage(self.view)
        s = self.web_page.settings()
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        s.setAttribute(QWebEngineSettings.WebAttribute.WebGLEnabled, True)
        self.view.setPage(self.web_page)

        self.channel = QWebChannel(self.web_page)
        self.channel.registerObject("pyBridge", self.bridge)
        self.web_page.setWebChannel(self.channel)

        self.setCentralWidget(self.view)

        self.bridge.response_ready.connect(self._send_response_to_js)
        self.bridge.holo_lipsync.connect(self._js_lipsync)
        self.bridge.holo_stop.connect(self._js_stop)
        self.bridge.mood_signal.connect(self._js_mood)
        self.bridge.voice_state_signal.connect(self._js_voice_state)
        self.bridge.voice_turn_signal.connect(self._js_voice_turn)

        self._loaded = False
        self.view.loadFinished.connect(self._on_loaded)
        self.view.load(QUrl.fromLocalFile(str(_penther_ui_index())))

        self._stat_timer = QTimer(self)
        self._stat_timer.timeout.connect(self._push_stats)
        self._stat_timer.start(2000)

        # Global Hold-to-Talk (` key, VK_OEM_3 = 0xC0): hold to open PENTHER & speak, release to execute instantly
        self._ptt_active = False
        self._ptt_chunks: list = []
        self._ptt_stream = None
        self._ptt_timer = QTimer(self)
        self._ptt_timer.setInterval(30)
        self._ptt_timer.timeout.connect(self._poll_backtick_ptt)
        if sys.platform == "win32":
            self._ptt_timer.start()

        # Persistent SQLite reminder scheduler (checks every 15s)
        self._reminder_timer = QTimer(self)
        self._reminder_timer.setInterval(15000)
        self._reminder_timer.timeout.connect(self._check_due_reminders)
        self._reminder_timer.start()

        # System Tray icon (keeps PENTHER running in tray + Mic Off + Windows Autostart)
        self._really_quit = False
        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(self.windowIcon(), self)
            menu = QMenu(self)
            act_open = QAction("Open PENTHER", self)
            act_open.triggered.connect(self._bring_to_front)
            self._act_mic = QAction("Mic On", self, checkable=True)
            self._act_mic.setChecked(True)
            self._act_mic.toggled.connect(self._toggle_mic_from_tray)
            self._act_auto = QAction("Start with Windows", self, checkable=True)
            try:
                from core.services.daily_assistant import is_windows_autostart_enabled
                self._act_auto.setChecked(is_windows_autostart_enabled())
            except Exception:
                pass
            self._act_auto.toggled.connect(self._toggle_autostart_from_tray)
            act_quit = QAction("Quit PENTHER", self)
            act_quit.triggered.connect(self._quit_from_tray)
            menu.addAction(act_open)
            menu.addAction(self._act_mic)
            menu.addAction(self._act_auto)
            menu.addSeparator()
            menu.addAction(act_quit)
            self.tray.setContextMenu(menu)
            self.tray.setToolTip("PENTHER AI Companion")
            self.tray.activated.connect(lambda r: self._bring_to_front() if r == QSystemTrayIcon.ActivationReason.DoubleClick else None)
            self.tray.show()

    def _on_loaded(self, ok: bool):
        if not ok:
            return
        self._loaded = True
        qwc = ""
        f = QFile(":/qtwebchannel/qwebchannel.js")
        if f.open(QIODevice.OpenModeFlag.ReadOnly):
            qwc = bytes(f.readAll()).decode("utf-8", errors="ignore")
            f.close()

        # Migrate legacy tasks / planner / memory into localStorage only if empty
        from memory.db_manager import db
        onboarding_done = (db.get_preference("onboarding_done") == "true") or bool(
            self.store.state.get("onboarding_done")
        )
        migrated = {
            "tasks": [{"text": str(t), "when": "", "done": False} for t in self.store.state.get("tasks", [])],
            "plan": [{"text": str(p), "when": "", "done": False} for p in self.store.state.get("planner_events", [])],
            "memory": [{"text": str(m), "when": "", "done": False} for m in self.store.state.get("learned_facts", [])],
        }

        bootstrap_js = f"""
        {qwc}
        (function() {{
          window.__pentherPending = {{}};
          window.__pentherReqSeq = 0;
          window.__pentherResolve = function(id, ok, payload) {{
            var p = window.__pentherPending[id];
            if (!p) return;
            delete window.__pentherPending[id];
            if (ok) {{
              try {{ p.resolve(JSON.parse(payload)); }} catch(e) {{ p.resolve(payload); }}
            }} else {{
              p.reject(new Error(payload || "Backend error"));
            }}
          }};
          if (typeof QWebChannel !== "undefined" && typeof qt !== "undefined") {{
            new QWebChannel(qt.webChannelTransport, function(channel) {{
              window.__pyBridge = channel.objects.pyBridge;
              window.penther = window.penther || {{}};
              window.penther.backend = function(action, payload) {{
                return new Promise(function(resolve, reject) {{
                  var id = "r" + (++window.__pentherReqSeq);
                  window.__pentherPending[id] = {{ resolve: resolve, reject: reject }};
                  window.__pyBridge.invoke(id, action, JSON.stringify(payload || {{}}));
                }});
              }};
            }});
          }}
          var mig = {json.dumps(migrated, ensure_ascii=False)};
          try {{
            ["tasks", "plan", "memory"].forEach(function(k) {{
              if (!localStorage.getItem("penther." + k) && mig[k] && mig[k].length) {{
                localStorage.setItem("penther." + k, JSON.stringify(mig[k]));
              }}
            }});
          }} catch(e) {{}}
          if (window.holo && !window.holo.__pyHooked) {{
            window.holo.__pyHooked = true;
            window.__pyVoiceActive = true;
            var origSpeak = window.holo.speak;
            window.holo.speak = function(text, doneCb) {{
              if (doneCb) doneCb();
            }};
          }}
          if (!{str(onboarding_done).lower()} && !document.getElementById("penther-onboard")) {{
            var ov = document.createElement("div");
            ov.id = "penther-onboard";
            ov.style.cssText = "position:fixed;inset:0;background:rgba(4,9,17,0.88);backdrop-filter:blur(10px);z-index:9999;display:flex;align-items:center;justify-content:center;font-family:inherit;color:#e6f1ff;";
            ov.innerHTML = '<div style="width:420px;background:#0b1524;border:1px solid #1e3a5f;border-radius:16px;padding:22px;box-shadow:0 20px 60px rgba(0,0,0,0.6);">'
              + '<h2 style="margin:0 0 6px;color:#3cc4ff;font-size:18px;">Welcome to PENTHER</h2>'
              + '<p style="margin:0 0 14px;color:#93a8c7;font-size:12px;">Quick setup — saved to encrypted memory:</p>'
              + '<label style="font-size:12px;color:#cbd5e1;">1. Your Name</label>'
              + '<input id="ob-name" placeholder="e.g. Parth" style="width:100%;box-sizing:border-box;margin:4px 0 10px;padding:8px 10px;border-radius:8px;border:1px solid #243b55;background:#07101c;color:#fff;">'
              + '<label style="font-size:12px;color:#cbd5e1;">2. Avatar Choice</label>'
              + '<select id="ob-avatar" style="width:100%;margin:4px 0 10px;padding:8px 10px;border-radius:8px;border:1px solid #243b55;background:#07101c;color:#fff;">'
              + '<option>Hologram Girl</option><option>3D Digital Human</option><option>Cyber Orb</option></select>'
              + '<label style="font-size:12px;color:#cbd5e1;">3. Preferred Language</label>'
              + '<select id="ob-lang" style="width:100%;margin:4px 0 10px;padding:8px 10px;border-radius:8px;border:1px solid #243b55;background:#07101c;color:#fff;">'
              + '<option>Gujarati-English Mix</option><option>Gujarati</option><option>English</option><option>Hindi</option></select>'
              + '<label style="font-size:12px;color:#cbd5e1;">4. Main Goal</label>'
              + '<input id="ob-goal" placeholder="e.g. Daily assistant, WhatsApp & coding" style="width:100%;box-sizing:border-box;margin:4px 0 10px;padding:8px 10px;border-radius:8px;border:1px solid #243b55;background:#07101c;color:#fff;">'
              + '<label style="font-size:12px;color:#cbd5e1;">5. Your City</label>'
              + '<input id="ob-city" placeholder="e.g. Ahmedabad" style="width:100%;box-sizing:border-box;margin:4px 0 14px;padding:8px 10px;border-radius:8px;border:1px solid #243b55;background:#07101c;color:#fff;">'
              + '<button id="ob-save" style="width:100%;padding:10px;border:none;border-radius:10px;background:#3cc4ff;color:#04101c;font-weight:700;cursor:pointer;">Save & Start PENTHER</button>'
              + '<div id="ob-err" style="color:#ff5c6c;font-size:11px;margin-top:8px;"></div></div>';
            document.body.appendChild(ov);
            document.getElementById("ob-save").onclick = async function() {{
              var nm = document.getElementById("ob-name").value.trim();
              if (!nm) {{ document.getElementById("ob-err").textContent = "Please enter your name."; return; }}
              try {{
                await window.penther.backend("onboarding.save", {{
                  name: nm,
                  avatar: document.getElementById("ob-avatar").value,
                  language: document.getElementById("ob-lang").value,
                  goal: document.getElementById("ob-goal").value.trim(),
                  city: document.getElementById("ob-city").value.trim()
                }});
                ov.remove();
              }} catch (e) {{
                document.getElementById("ob-err").textContent = e.message;
              }}
            }};
          }}
        }})();
        """
        self.web_page.runJavaScript(bootstrap_js)
        self._push_stats()
        try:
            startup_ms = (time.perf_counter() - _APP_T0) * 1000.0
            proc = psutil.Process(os.getpid())
            ram_mb = proc.memory_info().rss / (1024 * 1024)
            cpu_pct = proc.cpu_percent(interval=None)
            logger.info(f"[PERF] startup={startup_ms:.1f}ms | idle_ram={ram_mb:.1f}MB | idle_cpu={cpu_pct:.1f}%")
        except Exception:
            pass

    def _set_animations_paused(self, paused: bool):
        if self._anim_paused == paused or not getattr(self, "_loaded", False):
            return
        self._anim_paused = paused
        state_js = "true" if paused else "false"
        self.web_page.runJavaScript(
            f"(function(p){{ document.documentElement.style.setProperty('animation-play-state', p?'paused':'running'); "
            f"if(window.holo&&window.holo.setPaused) window.holo.setPaused(p); }})({state_js});"
        )

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange:
            self._set_animations_paused(self.isMinimized())
        super().changeEvent(event)

    def hideEvent(self, event):
        self._set_animations_paused(True)
        super().hideEvent(event)

    def showEvent(self, event):
        self._set_animations_paused(False)
        self._idle_anim_timer.start()
        super().showEvent(event)

    def _poll_backtick_ptt(self):
        """Global ` (backtick) hold-to-talk: press & hold brings PENTHER up and records; release executes immediately."""
        if getattr(self.bridge, "_mic_muted", False):
            return
        try:
            import ctypes
            pressed = bool(ctypes.windll.user32.GetAsyncKeyState(0xC0) & 0x8000)
        except Exception:
            return
        if pressed and not self._ptt_active:
            self._start_ptt()
        elif not pressed and self._ptt_active:
            self._stop_ptt()

    def _bring_to_front(self):
        """Reliably restore and focus PENTHER above any desktop/foreground app on Windows."""
        self._set_animations_paused(False)
        if self.isMinimized() or not self.isVisible():
            self.showNormal()
        self.raise_()
        self.activateWindow()
        if sys.platform == "win32":
            try:
                import ctypes
                user32 = ctypes.windll.user32
                kernel32 = ctypes.windll.kernel32
                hwnd = int(self.winId())
                user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                fg = user32.GetForegroundWindow()
                fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
                cur_tid = kernel32.GetCurrentThreadId()
                if fg_tid and fg_tid != cur_tid:
                    user32.AttachThreadInput(fg_tid, cur_tid, True)
                user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0040)
                user32.SetWindowPos(hwnd, -2, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0040)
                user32.SetForegroundWindow(hwnd)
                if fg_tid and fg_tid != cur_tid:
                    user32.AttachThreadInput(fg_tid, cur_tid, False)
            except Exception:
                pass

    def _start_ptt(self):
        self._ptt_active = True
        self._ptt_chunks = []
        try:
            self.bridge.voice_loop.interrupt()
        except Exception:
            pass
        self._bring_to_front()
        self._js_voice_state("listening")
        try:
            import sounddevice as sd
            def _cb(indata, _frames, _time, _status):
                if self._ptt_active:
                    self._ptt_chunks.append(indata.copy().flatten())
            self._ptt_stream = sd.InputStream(samplerate=16000, channels=1, dtype="int16", blocksize=1600, callback=_cb)
            self._ptt_stream.start()
        except Exception:
            self._ptt_stream = None

    def _stop_ptt(self):
        self._ptt_active = False
        if self._ptt_stream is not None:
            try:
                self._ptt_stream.stop()
                self._ptt_stream.close()
            except Exception:
                pass
            self._ptt_stream = None
        chunks = list(self._ptt_chunks)
        self._ptt_chunks = []
        self.bridge.process_ptt_audio(chunks)

    def _send_response_to_js(self, req_id: str, ok: bool, payload: str):
        if self._loaded:
            self.web_page.runJavaScript(
                f"if(window.__pentherResolve) window.__pentherResolve({json.dumps(req_id)}, {str(ok).lower()}, {json.dumps(payload)});"
            )

    def _js_lipsync(self, text: str, duration: float):
        if self._loaded:
            self.web_page.runJavaScript(
                f"window.__pyVoiceActive=true; if(window.holo&&window.holo.lipsync) window.holo.lipsync({json.dumps(text)}, {duration:.2f});"
            )

    def _js_stop(self):
        if self._loaded:
            self.web_page.runJavaScript(
                "window.__pyVoiceActive=false; if(window.holo&&window.holo.stop) window.holo.stop();"
            )

    def _js_mood(self, name: str, seconds: int):
        if self._loaded:
            self.web_page.runJavaScript(
                f"if(window.penther&&window.penther.setMood) window.penther.setMood({json.dumps(name)}, {int(seconds)});"
            )

    def _js_voice_state(self, state: str):
        if not self._loaded:
            return
        labels = {"idle": "Ready", "listening": "Listening…", "thinking": "Thinking…", "speaking": "Speaking"}
        lbl = labels.get(state, "Ready")
        mood_map = {"idle": "calm", "listening": "listening", "thinking": "thinking", "speaking": "calm"}
        m = mood_map.get(state, "calm")
        self.web_page.runJavaScript(
            f"if(window.holo) window.holo.setState({json.dumps(state)});"
            f"var st=document.getElementById('st'); if(st) st.textContent={json.dumps(lbl)};"
            f"if(window.penther&&window.penther.setMood) window.penther.setMood({json.dumps(m)}, 12);"
        )

    def _js_voice_turn(self, user_txt: str, reply_txt: str):
        if not self._loaded:
            return
        self.web_page.runJavaScript(
            f"(function(){{var l=document.getElementById('log');if(!l)return;"
            f"var u=document.createElement('div');u.className='m u';u.textContent={json.dumps(user_txt)};l.append(u);"
            f"var a=document.createElement('div');a.className='m ';a.textContent={json.dumps(reply_txt)};l.append(a);"
            f"l.scrollTop=1e9;}})();"
        )

    def _push_stats(self):
        if not self._loaded:
            return
        try:
            st = collect_psutil_stats()
            self.web_page.runJavaScript(
                f"if(window.penther&&window.penther.setStats) window.penther.setStats({json.dumps(st)});"
            )
        except Exception:
            pass

    def _check_due_reminders(self):
        try:
            from core.services.daily_assistant import check_due_reminders
            for rem in check_due_reminders():
                msg = f"Reminder: {rem['task']}"
                self._js_voice_turn("Reminder", msg)
                if self.tray:
                    self.tray.showMessage("PENTHER Reminder", rem["task"], QSystemTrayIcon.MessageIcon.Information, 6000)
                if self.voice and getattr(self.voice, "tts_enabled", False):
                    self.voice.speak(msg)
        except Exception:
            pass

    def _toggle_mic_from_tray(self, checked: bool):
        self.bridge._mic_muted = not checked
        if not checked:
            self.bridge.voice_loop.stop()
            self._js_voice_state("idle")
        if hasattr(self, "_act_mic"):
            self._act_mic.setText("Mic On" if checked else "Mic Off (Muted)")

    def _toggle_autostart_from_tray(self, checked: bool):
        try:
            from core.services.daily_assistant import set_windows_autostart
            set_windows_autostart(checked)
        except Exception:
            pass

    def _quit_from_tray(self):
        self._really_quit = True
        self.close()

    def closeEvent(self, event):
        if not getattr(self, "_really_quit", False) and getattr(self, "tray", None) and self.tray.isVisible():
            event.ignore()
            self.hide()
            self.tray.showMessage("PENTHER", "Background ma chalu chhe (` dabavine boljo).", QSystemTrayIcon.MessageIcon.Information, 2500)
            return
        try:
            self.bridge.voice_loop.stop()
            if self.gesture_engine:
                self.gesture_engine.stop()
        except Exception:
            pass
        self.store.save()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PENTHER")
    win = PentherPcWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
