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
from core.pipeline.chat_pipeline import CoreChatPipeline
from core.voice.voice_loop import CoreVoiceLoop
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
    voice_state_signal = Signal(str)
    voice_turn_signal = Signal(str, str)

    def __init__(
        self,
        store: PersistenceService,
        brain,
        voice: VoiceService,
        security: SecurityVaultService,
        agents: SpecialistAgentsService,
        gesture=None,
        parent=None,
    ):
        super().__init__(parent)
        self.store = store
        self.core_pipeline = brain if isinstance(brain, CoreChatPipeline) else CoreChatPipeline()
        self.brain = self.core_pipeline
        self.voice = voice
        self.security = security
        self._agents = agents
        self._gesture = gesture
        self._file_intel = None
        self._hybrid_active = False
        self._mic_muted = False
        self.voice_loop = CoreVoiceLoop(
            pipeline=self.core_pipeline,
            on_state=self.voice_state_signal.emit,
            on_turn=self.voice_turn_signal.emit,
            on_lipsync=self.holo_lipsync.emit,
            on_lipsync_stop=self.holo_stop.emit,
            speak_fn=self._speak_blocking,
        )
        self.voice_loop.voice_service = self.voice

    @property
    def gesture(self):
        if self._gesture is None:
            from ui.penther_pc.gesture_engine import GestureEngine
            self._gesture = GestureEngine()
        return self._gesture

    @property
    def file_intel(self):
        if self._file_intel is None:
            from ui.penther_pc.file_intel import FileIntelligenceService
            self._file_intel = FileIntelligenceService()
        return self._file_intel

    @property
    def agents(self):
        return self._agents

    @Slot(str, str, str)
    def invoke(self, req_id: str, action: str, payload_json: str):
        """Dispatch action on a worker thread so UI & WebGL hologram never block."""
        def _worker():
            try:
                payload = json.loads(payload_json) if payload_json else {}
                res = self._dispatch(action, payload)
                try:
                    self.response_ready.emit(req_id, True, json.dumps(res, ensure_ascii=False))
                except RuntimeError:
                    pass
            except Exception as exc:
                try:
                    self.response_ready.emit(req_id, False, str(exc))
                except RuntimeError:
                    pass

        threading.Thread(target=_worker, daemon=True).start()

    def _dispatch(self, action: str, payload: dict):
        if action == "chat":
            text = (payload.get("text") or "").strip()
            if not text:
                return ""
            res = self.core_pipeline.process(text)
            reply = res.get("reply", "")
            if self.voice and getattr(self.voice, "tts_enabled", False) and reply:
                def _on_start(txt, sec):
                    try:
                        self.holo_lipsync.emit(txt, float(sec))
                    except RuntimeError:
                        pass

                def _on_end():
                    try:
                        self.holo_stop.emit()
                    except RuntimeError:
                        pass

                self.voice.speak(reply[:240], on_start=_on_start, on_end=_on_end)
            return reply

        if action == "voice.toggle":
            on = bool(payload.get("on", not self.voice_loop.running))
            self._mic_muted = not on
            self.voice.tts_enabled = on
            if on:
                self.voice_loop.start()
            else:
                self.voice_loop.stop()
            return {"voice_on": on, "mic_muted": self._mic_muted, "timings": self.voice_loop.last_timings}

        if action == "mic.toggle":
            muted = payload.get("muted")
            self._mic_muted = (not self._mic_muted) if muted is None else bool(muted)
            if self._mic_muted:
                self.voice_loop.stop()
                self.voice_state_signal.emit("idle")
            return {"mic_muted": self._mic_muted}

        if action == "autostart.status":
            from core.services.daily_assistant import is_windows_autostart_enabled
            return {"enabled": is_windows_autostart_enabled()}

        if action == "autostart.toggle":
            from core.services.daily_assistant import is_windows_autostart_enabled, set_windows_autostart
            want = payload.get("enabled")
            if want is None:
                want = not is_windows_autostart_enabled()
            ok, msg = set_windows_autostart(bool(want))
            return {"ok": ok, "enabled": is_windows_autostart_enabled(), "message": msg}

        if action == "memory.list":
            from memory.db_manager import db
            return {"facts": db.get_all_facts() or [], "notes": db.get_notes() or []}

        if action == "memory.delete":
            from memory.db_manager import db
            text = (payload.get("text") or "").strip()
            deleted = db.delete_fact(text) if text else False
            return {"deleted": deleted, "text": text}

        if action == "vision.analyse":
            img_b64 = (payload.get("image") or "").strip()
            if img_b64:
                return self._analyse_image_b64(img_b64)
            # Capture current screen and analyse via Vision AI
            try:
                import asyncio
                import io
                from PIL import ImageGrab
                shot = ImageGrab.grab()
                shot.thumbnail((1280, 720))
                buf = io.BytesIO()
                shot.save(buf, format="JPEG", quality=80)
                screen_b64 = base64.b64encode(buf.getvalue()).decode("ascii")
                info = WindowsControlService.get_foreground_window_info()
                win_title = info.get("title") or "Desktop"
                res = asyncio.run(
                    self.core_pipeline.router.generate(
                        f"Active window: {win_title}. Briefly explain what is on this screen.",
                        complexity="vision",
                        image_b64=screen_b64,
                    )
                )
                return res or WindowsControlService.build_screen_guidance(info)
            except Exception:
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

        if action == "onboarding.status":
            from memory.db_manager import db
            done = (db.get_preference("onboarding_done") == "true") or bool(
                self.store.state.get("onboarding_done")
            )
            return {
                "done": done,
                "name": db.get_preference("user_name") or self.store.state.get("user_name", ""),
                "avatar": db.get_preference("avatar_choice") or "Hologram Girl",
            }

        if action == "onboarding.save":
            from memory.db_manager import db
            name = (payload.get("name") or "").strip()
            if not name:
                raise ValueError("Please enter your name.")
            avatar = (payload.get("avatar") or "Hologram Girl").strip()
            language = (payload.get("language") or "Gujarati-English Mix").strip()
            goal = (payload.get("goal") or "").strip()
            city = (payload.get("city") or "").strip()

            db.save_preference("user_name", name)
            db.save_preference("avatar_choice", avatar)
            db.save_preference("preferred_language", language)
            if goal:
                db.save_preference("primary_goal", goal)
                db.save_fact(f"User's primary goal with PENTHER: {goal}.")
            if city:
                db.save_preference("user_city", city)
                db.save_fact(f"User's city: {city}.")
            db.save_fact(f"User's name is {name}. Preferred avatar: {avatar}. Language: {language}.")
            db.save_preference("onboarding_done", "true")

            self.store.state["onboarding_done"] = True
            self.store.state["user_name"] = name
            self.store.state["language"] = language
            self.store.save()
            return {"saved": True, "name": name, "avatar": avatar}

        if action == "settings.save":
            model = (payload.get("model") or "").strip()
            if model:
                self.core_pipeline.set_model(model)
                self.store.state["ai_model"] = model
                self.store.save()
            return {"model": model or self.core_pipeline.router.ollama_model}

        if action == "dashboard.sync":
            from core.tool_manager.manager import tool_manager
            from memory.db_manager import db
            facts = db.get_all_facts() or []
            tasks = self.store.state.get("tasks", [])
            norm_tasks = [
                t if isinstance(t, dict) else {"text": str(t), "when": "", "done": False}
                for t in tasks
            ]
            plan = self.store.state.get("planner_events", [])
            norm_plan = [
                p if isinstance(p, dict) else {"text": str(p), "when": "", "done": False}
                for p in plan
            ]
            return {
                "memory": [{"text": str(f), "when": "", "done": False} for f in facts],
                "tasks": norm_tasks,
                "plan": norm_plan,
                "skills": sorted(t["name"] for t in tool_manager.list_tools()),
                "character": {
                    "user_name": db.get_preference("user_name") or "Parth",
                    "avatar": db.get_preference("avatar_choice") or "Hologram Girl",
                    "language": db.get_preference("preferred_language") or "Gujarati-English Mix",
                },
                "settings": {
                    "provider": self.core_pipeline.router.default_provider,
                    "model": self.core_pipeline.router.ollama_model,
                },
            }

        if action == "memory.add":
            from memory.db_manager import db
            text = (payload.get("text") or "").strip()
            if text:
                db.save_fact(text)
            return {"saved": True}

        if action == "tasks.save":
            items = payload.get("items") or []
            self.store.state["tasks"] = items
            self.store.save()
            return {"saved": len(items)}

        if action == "plan.save":
            items = payload.get("items") or []
            self.store.state["planner_events"] = items
            self.store.save()
            return {"saved": len(items)}

        if action == "pilot.run":
            from core.automation.pilot import pilot_engine
            goal = (payload.get("goal") or "").strip()
            return pilot_engine.run_task(goal, router=self.core_pipeline.router)

        if action == "pilot.stop":
            from core.automation.pilot import pilot_engine
            pilot_engine.stop()
            return {"stopped": True}

        raise NotImplementedError("Not implemented yet")

    def process_ptt_audio(self, pcm_chunks: list, on_done=None):
        """Transcribe Push-to-Talk (` key) audio immediately and run CoreChatPipeline."""
        def _worker():
            try:
                import numpy as np
                from core.voice.stt_engine import stt_engine
                if not pcm_chunks:
                    self.voice_state_signal.emit("idle")
                    return
                raw_audio = np.concatenate(pcm_chunks)
                transcript = (stt_engine.transcribe_pcm(raw_audio) or "").strip()
                if not transcript:
                    self.voice_state_signal.emit("idle")
                    return
                self.voice_state_signal.emit("thinking")
                res = self.core_pipeline.process(transcript)
                reply = (res.get("reply") or "").strip()
                self.voice_turn_signal.emit(transcript, reply)
                if on_done:
                    on_done(transcript, reply)
                if self.voice and getattr(self.voice, "tts_enabled", False) and reply:
                    def _on_start(txt, sec):
                        try:
                            self.holo_lipsync.emit(txt, float(sec))
                        except RuntimeError:
                            pass
                    def _on_end():
                        try:
                            self.holo_stop.emit()
                            self.voice_state_signal.emit("idle")
                        except RuntimeError:
                            pass
                    self.voice_state_signal.emit("speaking")
                    self.voice.speak(reply[:240], on_start=_on_start, on_end=_on_end)
                else:
                    self.voice_state_signal.emit("idle")
            except Exception:
                try:
                    self.voice_state_signal.emit("idle")
                except RuntimeError:
                    pass

        threading.Thread(target=_worker, daemon=True).start()

    def _speak_blocking(self, text: str):
        if self.voice:
            self.voice.speak_blocking(text)

    def _analyse_image_b64(self, img_b64: str) -> str:
        raw_b64 = img_b64.split(",", 1)[-1]
        data = base64.b64decode(raw_b64)
        import asyncio
        import cv2
        import numpy as np
        arr = np.frombuffer(data, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Invalid image data.")
        try:
            res = asyncio.run(
                self.core_pipeline.router.generate(
                    "Describe what you see in this camera frame briefly.",
                    complexity="vision",
                    image_b64=raw_b64,
                )
            )
            if res and not res.startswith("AI response ma error") and not res.startswith("Error:"):
                return res
        except Exception:
            pass
        h, w = img.shape[:2]
        brightness = float(img.mean())
        return f"Camera frame captured ({w}x{h}), avg brightness: {brightness:.1f}/255."


def collect_psutil_stats() -> dict:
    """Return {cpu, ram, disk} integers 0..100 for penther.setStats()."""
    cpu = int(round(psutil.cpu_percent(interval=None)))
    ram = int(round(psutil.virtual_memory().percent))
    disk = int(round(psutil.disk_usage(os.path.splitdrive(os.getcwd())[0] or "C:\\").percent))
    return {"cpu": cpu, "ram": ram, "disk": disk}
