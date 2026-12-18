# UGI AI - Known Issues & Mitigation Strategies (Post-Phase 1)

This document tracks known environment constraints, optional dependency statuses, and non-blocking warnings identified during the Phase 1 audit and refactoring.

---

## 1. Optional Python Packages Not Installed in Current Virtual Environment
The core system functions cleanly without these optional packages, but the following peripheral modules catch `ImportError` gracefully when invoked:

1. **`plyer` (for `core.communication.notifier`)**
   - *Status:* Optional desktop notification provider.
   - *Mitigation:* System falls back to Windows system toast / PowerShell notifications.
   - *Remedy:* Run `pip install plyer` if custom plyer-specific notifications are desired.

2. **`pywhatkit` (for `core.communication.whatsapp_sender`)**
   - *Status:* Optional direct WhatsApp web automation helper.
   - *Mitigation:* WhatsApp dispatch falls back to `webbrowser.open("https://web.whatsapp.com/...")`.
   - *Remedy:* Run `pip install pywhatkit` if automated typing is desired.

3. **`mcp` (for `core.tool_manager.mcp_client`)**
   - *Status:* Model Context Protocol client library.
   - *Mitigation:* System checks `if mcp_command:` in `orchestrator.py` and bypasses MCP connection if not configured.
   - *Remedy:* Run `pip install mcp` if external MCP servers are connected.

4. **`livekit` (for `core.voice.livekit_agent`)**
   - *Status:* Real-time WebRTC audio worker for cloud LiveKit integration.
   - *Mitigation:* `main.py` checks `if settings.get("LIVEKIT_URL") and settings.get("LIVEKIT_API_KEY"):` before starting the worker thread.
   - *Remedy:* Run `pip install livekit livekit-agents` if LiveKit cloud agent is used.

5. **`deepface` (for `core.vision.face_security` / `digital_human.vision_manager`)**
   - *Status:* High-accuracy deep facial recognition.
   - *Mitigation:* Fallback mock/OpenCV Haar-cascade recognition activates automatically:
     `[VISION] DeepFace not installed. Running in Mock Recognition mode.`
   - *Remedy:* Run `pip install deepface` for deep neural biometric matching.

---

## 2. Windows Environment Notes

1. **`.git` Folder Permissions on Windows Drive**
   - *Symptom:* `git branch` or `git commit` commands executed from standard user shells in certain Windows subfolders may report `Permission denied` on `.git/refs/heads/...lock`.
   - *Mitigation:* All code changes have been tracked and backed up independently in `backup_phase1.zip`.

2. **Network Sandbox Access for LLM Calls**
   - *Symptom:* `test_verification.py` initiates live cloud calls to `api.openai.com` via `model_router.generate()`. In offline or sandbox environments without open external network access, this test waits for socket timeout.
   - *Mitigation:* The local health check script `verify_system.py` uses offline-first mock initialization and passes 100% reliably.

3. **Audio Hardware Access**
   - *Symptom:* When multiple headless background processes attempt to open Pygame audio mixer simultaneously, Windows DirectSound or WASAPI audio device locks may occur.
   - *Mitigation:* `StreamingTTS._init_audio_mixer()` and `TTSEngine._init_audio_mixer()` include try/except blocks and verify `if not pygame.mixer.get_init():` before initializing.

