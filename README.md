# 🚀 UGI AI Lite Pro - Advanced Desktop Assistant

**UGI AI Lite Pro** is a cutting-edge, JARVIS-like artificial intelligence assistant designed specifically for Windows. It goes beyond simple chat bots by directly integrating with the operating system, possessing actual "vision," and operating with extreme security and robustness.

## ✨ Core Capabilities

### 1. 🎙️ Always-On Voice & Vision
* **Wake Word Activation:** Continuously listens for the "Hey Jarvis" wake word using highly optimized, low-CPU background threads (OpenWakeWord).
* **Proactive Screen Observer:** A background AI agent that silently monitors the screen every 60 seconds. If it detects a critical error or crash on the user's screen, it proactively wakes up and offers a solution without the user having to ask.

### 2. 🛡️ Military-Grade Security & Privacy
* **True Encrypted Memory:** All user facts, chat history, and contextual data are stored in a SQLite database encrypted with **PBKDF2HMAC AES-256**. The encryption key is derived dynamically from a user PIN, ensuring physical data theft is useless.
* **Offline Fallback System:** Prioritizes cloud APIs (OpenAI/ElevenLabs) for speed, but features an automatic failover to a local LLM (Ollama) if the internet disconnects, ensuring 100% uptime and offline privacy.

### 3. 👻 Visual Automation (Ghosting)
* **Screen Reading & OCR:** Uses `EasyOCR` and `mss` to visually parse the entire screen.
* **Mouse Ghosting:** The AI can locate specific text or buttons on the screen, calculate their X, Y coordinates, and physically move the mouse to click them, allowing it to navigate legacy apps that lack APIs.

### 4. ⚙️ Self-Healing Watchdog
* **Crash Recovery:** Runs under a customized `Supervisor` process (`start.bat`). If the main UGI process experiences a fatal error, out-of-memory crash, or is killed unexpectedly, the supervisor detects the non-zero exit code and completely restores the AI within 5 seconds.

## 🛠️ Technology Stack
* **Language:** Python 3.10+
* **UI Framework:** PySide6 (Translucent, modern glassmorphism design)
* **AI Models:** OpenAI GPT-4o, Whisper (STT), ElevenLabs (TTS), Ollama (Llama 3)
* **Memory:** ChromaDB (Vector Knowledge Base), Encrypted SQLite (Context)
* **Computer Vision:** OpenCV, EasyOCR, MSS
* **Automation:** PyAutoGUI, PyGetWindow

---
*Built to be fast, secure, and genuinely proactive.*
