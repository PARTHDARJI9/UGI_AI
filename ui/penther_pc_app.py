"""
PENTHER PC — Full-Window Web UI Shell (penther_ui/index.html via QWebEngineView + QWebChannel)
Preserves all Python backend services (AiBrain, Ollama, Voice, Vision, Gesture,
8-Agent Specialists, Security Vault, Remote Tunnel, File Intel, Telemetry).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parents[1])
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from PySide6.QtCore import QFile, QIODevice, QTimer, QUrl
from PySide6.QtGui import QIcon
from PySide6.QtWebChannel import QWebChannel
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMainWindow

from ui.penther_pc.ai_brain import AiBrain
from ui.penther_pc.gesture_engine import GestureEngine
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
        self.brain = AiBrain(self.store)
        self.agents = SpecialistAgentsService(self.brain, self.security)
        self.gesture_engine = GestureEngine()

        self.bridge = PentherBridge(
            self.store,
            self.brain,
            self.voice,
            self.security,
            self.agents,
            self.gesture_engine,
            self,
        )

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

        self._loaded = False
        self.view.loadFinished.connect(self._on_loaded)
        self.view.load(QUrl.fromLocalFile(str(_penther_ui_index())))

        self._stat_timer = QTimer(self)
        self._stat_timer.timeout.connect(self._push_stats)
        self._stat_timer.start(2000)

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
            var origSpeak = window.holo.speak;
            window.holo.speak = function(text, doneCb) {{
              if (window.__pyVoiceActive) {{ if (doneCb) doneCb(); return; }}
              if (origSpeak) return origSpeak.call(window.holo, text, doneCb);
            }};
          }}
        }})();
        """
        self.web_page.runJavaScript(bootstrap_js)
        self._push_stats()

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

    def closeEvent(self, event):
        try:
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
