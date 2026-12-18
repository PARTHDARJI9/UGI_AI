# 🚀 UGI AI (Ultimate Gujarati Intelligence) - Nexus-Level Agentic OS

**UGI AI** is a cutting-edge, JARVIS-like artificial intelligence desktop assistant and Agentic Operating System designed specifically for Windows 10 and 11. It natively integrates with the operating system, possesses proactive computer vision, operates with military-grade PBKDF2HMAC AES-256 encryption, and communicates in natural Gujarati, English, and Hindi.

---

## ✨ Core Capabilities

### 1. 🎙️ Unified Always-On Voice & Speech Pipeline
* **Wake Word Activation:** Continuously listens for the "Hey Jarvis" / "Hey UGI" wake word using optimized low-CPU background threads (`core.wakeword`).
* **Speech-to-Text (STT):** High-accuracy Faster-Whisper and Vosk models fine-tuned for Gujarati and English code-switching (`core.voice.stt_engine`).
* **Text-to-Speech (TTS):** Natural, non-choppy Gujarati speech using Microsoft Edge Neural Voice (`gu-IN-DhwaniNeural`) with offline SAPI fallback and pre-cached responses (`core.voice.tts_engine`).
* **Voice Biometrics:** Voice print matching via `core.voice.voice_biometrics.VoiceAuthenticator`.

### 2. 👁️ Proactive Computer Vision & Ghosting
* **Autonomous Screen Observer:** Background agent monitoring the display every 60 seconds. Proactively detects crashes or errors and offers immediate assistance.
* **Screen OCR:** Uses `EasyOCR` and `mss` to read text on any window or application.
* **Mouse Ghosting:** Calculates exact coordinates on legacy and non-API applications to autonomously click buttons and navigate forms.
* **Webcam & Posture:** Face detection, intruder surveillance, and ergonomic posture tracking.

### 3. 🤖 Nexus Multi-Agent Architecture
* **Consolidated Agents (`core.agents`):**
  - **PlannerAgent:** Decomposes complex goals into multi-step missions.
  - **ResearcherAgent:** Gathers web and local intelligence.
  - **ExecutorAgent:** Runs PC tools and executes automated commands.
  - **VisionAgent:** Understands and reasons about screen and visual inputs.
  - **VerificationAgent:** Diagnoses task outcomes and triggers self-healing retry loops.
* **Central Tool Manager (`core.tool_manager`):** Enforces a 4-tier risk permission model (Low, Medium, High, Critical) with GUI approval dialogs for sensitive operations.

### 4. 🛡️ Military-Grade Security & 3-Tier Memory
* **True Encrypted Relational Storage:** SQLite database encrypted with **PBKDF2HMAC AES-256** located at `database/ugi_memory_encrypted.db`.
* **Vector Knowledge Base:** ChromaDB embeddings (`knowledge_base/chroma_db`) for contextual recall.
* **Sentry Mode & Vault:** Intruder face detection auto-locks the workstation; encrypted secrets vault for API keys.
* **Emergency Stop:** Immediate system killswitch on `Ctrl + Alt + Space`.

### 5. ⚙️ Self-Healing Watchdog
* **Supervisor (`ugi_supervisor.py`):** Automatically restarts crashed processes within 5 seconds and utilizes an LLM auto-healer to repair faulty code before rebooting.

---

## 🛠️ Technology Stack
* **Language:** Python 3.10+
* **GUI / Desktop Framework:** PySide6 (Translucent glassmorphism floating window & system tray)
* **Web & Mobile APIs:** FastAPI, WebSockets, Uvicorn
* **AI Models:** OpenAI GPT-4o, Faster-Whisper (STT), Microsoft Edge-TTS, Ollama (Llama 3 / Offline)
* **Memory & Storage:** ChromaDB (Vector Knowledge Base), Encrypted SQLite (Context Engine)
* **Computer Vision:** OpenCV, EasyOCR, MSS
* **Automation:** PyAutoGUI, PyGetWindow, Selenium

---

## 🚀 How to Run

### 1. Primary Startup (Recommended - With Watchdog & Auto-Healer)
Double click `start.bat` or run:
```powershell
.\start.bat
```

### 2. Silent Background Mode
Double click `start_hidden.vbs` to launch UGI silently without a command prompt window.

### 3. Desktop Hotkey Wake-Up
Run `python create_shortcut.py` once to register the global `Ctrl + Alt + U` hotkey and place the desktop shortcut.

### 4. Verify System Health
Run the comprehensive 7-system health check:
```powershell
.\venv\Scripts\python.exe verify_system.py
```

---

## 📚 Documentation
- [Folder Structure](file:///f:/UGI_AI/docs/FOLDER_STRUCTURE.md)
- [Module Migration Map](file:///f:/UGI_AI/docs/MODULE_MIGRATION_MAP.md)
- [Refactoring Changelog](file:///f:/UGI_AI/docs/REFACTORING_CHANGELOG.md)
- [Known Issues & Mitigations](file:///f:/UGI_AI/docs/KNOWN_ISSUES.md)
- [Architecture Deep-Dive](file:///f:/UGI_AI/ARCHITECTURE.md)
- [Full Project Details (Gujarati/English)](file:///f:/UGI_AI/UGI_AI_PROJECT_FULL_DETAILS.txt)
