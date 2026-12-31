"""
PENTHER PC — QWebChannel Bridge connecting penther_ui/index.html to real Python services.
Implements all actions specified in penther_ui/PROMPT.md without faking unimplemented ones.
"""

from __future__ import annotations

import base64
import json
import os
import threading
from pathlib import Path

import psutil
from PySide6.QtCore import QObject, Signal, Slot

from core.communication.remote_tunnel import get_tunnel_manager
from ui.penther_pc.ai_brain import AiBrain
from ui.penther_pc.file_intel import FileIntelligenceService
from ui.penther_pc.gesture_engine import GestureEngine
from ui.penther_pc.services import (
    PersistenceService,
    SecurityVaultService,
    SpecialistAgentsService,
    SystemTelemetryService,
    VoiceService,
    WindowsControlService,
)


class PentherBridge(QObject):
    """Async QWebChannel bridge exposed to JavaScript as `pyBridge`."""

    response_ready = Signal(str, bool, str)
    holo_lipsync = Signal(str, float)
    holo_stop = Signal()
    mood_signal = Signal(str, int)

    def __init__(
        self,
        store: PersistenceService,
        brain: AiBrain,
        voice: VoiceService,
        security: SecurityVaultService,
        agents: SpecialistAgentsService,
        gesture: GestureEngine,
        parent=None,
    ):
        super().__init__(parent)
        self.store = store
        self.brain = brain
        self.voice = voice
        self.security = security
        self.agents = agents
        self.gesture = gesture
        self.file_intel = FileIntelligenceService()
        self._hybrid_active = False

    @Slot(str, str, str)
    def invoke(self, req_id: str, action: str, payload_json: str):
        """Dispatch action on a worker thread so UI & WebGL hologram never block."""
        def _worker():
            try:
                payload = json.loads(payload_json) if payload_json else {}
                res = self._dispatch(action, payload)
                self.response_ready.emit(req_id, True, json.dumps(res, ensure_ascii=False))
            except Exception as exc:
                self.response_ready.emit(req_id, False, str(exc))

        threading.Thread(target=_worker, daemon=True).start()

    def _dispatch(self, action: str, payload: dict):
        if action == "chat":
            text = (payload.get("text") or "").strip()
            if not text:
                return ""
            res = self.brain.process(text)
            reply = res.get("reply", "")
            if self.voice and getattr(self.voice, "tts_enabled", False) and reply:
                dur = max(1.5, min(18.0, len(reply) / 14.0))
                self.holo_lipsync.emit(reply[:240], dur)
                self._speak_blocking(reply[:240])
                self.holo_stop.emit()
            return reply

        if action == "voice.toggle":
            on = bool(payload.get("on", not self.voice.tts_enabled))
            self.voice.tts_enabled = on
            return {"voice_on": on}

        if action == "vision.analyse":
            img_b64 = (payload.get("image") or "").strip()
            if img_b64:
                return self._analyse_image_b64(img_b64)
            info = WindowsControlService.get_foreground_window_info()
            return WindowsControlService.build_screen_guidance(info)

        if action == "agent.run":
            agent_name = (payload.get("agent") or "Research Agent").strip()
            task = (payload.get("task") or "").strip()
            if not task:
                raise ValueError("Task text is required.")
            return self.agents.run_agent(agent_name, task)

        if action == "gesture.start":
            ok, msg = self.gesture.start()
            if not ok:
                raise RuntimeError(msg)
            return msg

        if action == "gesture.stop":
            self.gesture.stop()
            return "Gesture Control stopped."

        if action == "gesture.list":
            return [
                "Open Palm — Pause / Resume",
                "Index Finger — Air Mouse Move",
                "Pinch — Left Click",
                "Two Fingers — Scroll",
                "Fist — Volume / Media Control",
            ]

        if action == "hybrid.start":
            ok, msg = self.gesture.start()
            self._hybrid_active = ok
            if not ok:
                raise RuntimeError(msg)
            return "Hybrid Voice + Gesture Control active."

        if action == "hybrid.stop":
            self.gesture.stop()
            self._hybrid_active = False
            return "Hybrid Control stopped."

        if action == "automation.list":
            return self.store.state.get("automations", [])

        if action == "automation.run":
            cmd_id = (payload.get("command") or "").strip()
            allowed = {a["id"]: a for a in self.store.state.get("automations", [])}
            if cmd_id not in allowed:
                raise PermissionError(f"Command '{cmd_id}' is not in the allow-list.")
            item = allowed[cmd_id]
            return WindowsControlService.launch_pc_app(item.get("app", ""))

        if action == "remote.status":
            return get_tunnel_manager(port=8083).get_status()

        if action == "remote.start":
            pin = (payload.get("password") or payload.get("pin") or "").strip()
            if self.security.has_master_pin():
                ok, msg = self.security.verify_pin(pin)
                if not ok:
                    raise PermissionError(msg)
            elif not pin:
                raise PermissionError("Password/PIN required to start remote tunnel.")
            return get_tunnel_manager(port=8083).start_tunnel(port=8083, auto_download=False)

        if action == "remote.stop":
            return get_tunnel_manager(port=8083).stop_tunnel()

        if action == "files.summarise":
            folder = (payload.get("path") or str(Path.home() / "Documents")).strip()
            res = self.file_intel.search(folder, "", limit=15)
            return res

        if action == "telemetry.get":
            return SystemTelemetryService.snapshot()

        if action == "vault.unlock":
            pin = (payload.get("pin") or "").strip()
            if not self.security.has_master_pin():
                ok, msg = self.security.set_master_pin(pin)
                if not ok:
                    raise PermissionError(msg)
                return {"unlocked": True, "message": msg, "memories": self.security.load_vault_memories()}
            ok, msg = self.security.verify_pin(pin)
            if not ok:
                raise PermissionError(msg)
            return {"unlocked": True, "message": msg, "memories": self.security.load_vault_memories()}

        if action == "vault.lock":
            self.security.lock()
            return {"unlocked": False}

        if action == "settings.save":
            model = (payload.get("model") or "").strip()
            if model:
                self.brain.set_model(model)
            return {"model": self.brain.selected_model}

        raise NotImplementedError("Not implemented yet")

    def _speak_blocking(self, text: str):
        try:
            import sys
            if sys.platform == "win32":
                import win32com.client
                speed = float(self.store.state.get("voice_speed", 1.0))
                sp = win32com.client.Dispatch("SAPI.SpVoice")
                sp.Rate = max(-4, min(4, int((speed - 1.0) * 4)))
                sp.Speak(text)
        except Exception:
            pass

    def _analyse_image_b64(self, img_b64: str) -> str:
        raw_b64 = img_b64.split(",", 1)[-1]
        data = base64.b64decode(raw_b64)
        import cv2
        import numpy as np
        arr = np.frombuffer(data, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Invalid image data.")
        h, w = img.shape[:2]
        mean_bgr = img.mean(axis=(0, 1))
        brightness = float(mean_bgr.mean())
        return f"Camera/Image analysed ({w}x{h}), avg brightness: {brightness:.1f}/255."


def collect_psutil_stats() -> dict:
    """Return {cpu, ram, disk} integers 0..100 for penther.setStats()."""
    cpu = int(round(psutil.cpu_percent(interval=None)))
    ram = int(round(psutil.virtual_memory().percent))
    disk = int(round(psutil.disk_usage(os.path.splitdrive(os.getcwd())[0] or "C:\\").percent))
    return {"cpu": cpu, "ram": ram, "disk": disk}
