# UGI AI - System Architecture & Knowledge Graph

This document details the architectural layout, core subsystems, data pipelines, and component relationships of **UGI AI (Ultimate Gujarati Intelligence)** post Phase 1 Refactoring.

---

## 1. High-Level System Architecture

```mermaid
graph TD
    User([User: Voice / GUI / Mobile]) --> InputLayer

    subgraph InputLayer [Input Ingestion]
        WakeWord[OpenWakeWord 'Hey Jarvis']
        MicSTT[Faster-Whisper / Vosk STT]
        DeskGUI[PySide6 Translucent Window]
        MobileClient[Flutter Mobile App / WebSocket]
        GlobalHotkey[Global Hotkey Ctrl+Alt+U]
    end

    InputLayer --> Router[Intent Engine & Command Router]

    subgraph CoreBrain [Central AI Brain & Orchestration]
        Router --> ContextEngine[Context Engine]
        ContextEngine --> ModelRouter[Model Router: Fast / Slow / Vision]
        ModelRouter --> Orchestrator[Central AI Orchestrator]
        
        subgraph MultiAgentSystem [Consolidated Multi-Agent System]
            Planner[PlannerAgent]
            Researcher[ResearcherAgent]
            Executor[ExecutorAgent]
            VisionA[VisionAgent]
            Verifier[VerificationAgent / Service]
        end
        Orchestrator --> MultiAgentSystem
    end

    subgraph ToolingAndSecurity [Tool Execution & Governance]
        ToolManager[Tool Manager]
        PermSystem{Permission System: Risk Check}
        SecManager[Security Manager & Approval Dialog]
        
        MultiAgentSystem --> ToolManager
        ToolManager --> PermSystem
        PermSystem -->|Safe/Low| Execution[Tool Execution]
        PermSystem -->|High/Crit| SecManager --> Execution
    end

    subgraph AutomationSubsystems [Execution Subsystems]
        Execution --> PCControl[PC Controller & Automation]
        Execution --> BrowserAssist[Selenium Browser Assistant]
        Execution --> MemoryDB[(Encrypted SQLite & ChromaDB)]
        Execution --> VisionModule[Screen Reader & Ghosting]
        Execution --> Plugins[Plugin Engine]
    end

    subgraph OutputLayer [Response Vocalization & Display]
        Execution --> VoiceOutput[Unified StreamingTTS / Edge-TTS]
        Execution --> DisplayOutput[PySide6 UI / 3D Digital Human]
        Execution --> MobilePush[Mobile App State Update]
    end
```

---

## 2. Subsystem Domain Breakdown

### 2.1 Multi-Agent System (`core.agents`)
- **BaseAgent:** Dynamic JSON schema generation from `tool_manager.list_tools()`. Native tool invocation with parameter validation.
- **PlannerAgent:** Recursive goal decomposition and mission management (`core.mission_system`).
- **ResearcherAgent:** DuckDuckGo / web scraping for live real-time information retrieval.
- **ExecutorAgent:** Local Windows automation, application launching, and system management.
- **VisionAgent:** Screen perception, UI element localization, and image captioning.
- **VerificationAgent / VerificationService (`core.verification`):** Heuristic and LLM-driven post-action status verification and self-healing feedback.
- **Backward Compatibility:** Legacy ReAct calls via `core.agent.agent_manager.AgentManager` map directly to the unified agent package.

### 2.2 Voice Subsystem (`core.voice`)
- **Speech-to-Text (`core.voice.stt_engine`):** Dual-engine architecture utilizing Faster-Whisper for high accuracy code-switching (Gujarati/English) and Vosk for fast local fallback.
- **Text-to-Speech (`core.voice.tts_engine`):**
  - `SentenceBuffer`: Natural clause-aware streaming buffer eliminating robotic choppy phrasing.
  - `StreamingTTS`: Threaded background synthesizer with Edge-TTS (`gu-IN-DhwaniNeural`), offline SAPI fallback, and instant barge-in cancellation.
  - `TTSEngine`: Event-bus subscribed async speech driver.
- **Voice Biometrics (`core.voice.voice_biometrics`):** Speaker verification based on acoustic feature matching.
- **Voice Coordinator (`core.voice.voice_coordinator`):** State orchestration across microphone listening, wake word detection, and audio playback.

### 2.3 Security & Vault Subsystem (`core.security`)
- **Command Filtering & Blacklisting (`core.security.security_manager`):** Blocks destructive commands (`rm -rf`, `format`, `del /s`) and requests GUI confirmation for sensitive operations.
- **Encrypted Secrets Vault (`core.security.vault`):** Fernet / PBKDF2HMAC AES-256 encrypted storage for third-party API keys and credentials.
- **Sentry Mode (`core.security.sentry_mode`):** Camera-based presence detection that locks Windows if an unrecognized face is detected.
- **Emergency Stop (`core.security.emergency_stop`):** System-wide emergency killswitch bound to `Ctrl + Alt + Space`.
- **JWT Auth (`core.security.auth_manager`):** Token generation and verification for paired mobile clients.

### 2.4 Plugin Subsystem (`core.plugins` & `plugins/`)
- **Standardized Plugin Format:** Directory structure with `manifest.json` declaring plugin metadata, version, and explicit permission grants (`network`, `filesystem`, `smart_home`).
- **PluginManager (`core.plugins.plugin_manager`):** Dynamic discovery, lifecycle execution (`on_load`, `on_unload`), permission auditing, and AI tool schema registration.

### 2.5 API Gateway (`api/`)
- **Unified Gateway Factory (`api.gateway.create_api_gateway`):**
  - Mounts Admin Panel REST and WebSocket endpoints (`/admin`).
  - Mounts Mobile Control Server (`/mobile`).
  - Direct PC Control REST API.
  - Health check and telemetry endpoints.

---

## 3. Database & Memory Architecture

```mermaid
erDiagram
    CONVERSATION_HISTORY {
        INTEGER id PK
        TEXT role
        TEXT content
        DATETIME timestamp
    }
    SAVED_FACTS {
        INTEGER id PK
        TEXT fact
        DATETIME created_at
        REAL relevance_weight
    }
    MISSIONS {
        INTEGER id PK
        TEXT title
        TEXT goal
        TEXT status
        DATETIME created_at
    }
    TASKS {
        INTEGER id PK
        INTEGER mission_id FK
        TEXT title
        TEXT instructions
        TEXT status
        TEXT assigned_agent
        TEXT result
    }
    SECURITY_LOGS {
        INTEGER id PK
        TEXT event_type
        TEXT details
        DATETIME timestamp
    }
    MISSIONS ||--o{ TASKS : contains
```

---

## 4. Crash Recovery & Resilience Architecture

```mermaid
sequenceDiagram
    participant User
    participant Bat as start.bat
    participant Sup as ugi_supervisor.py
    participant Core as launch_ugi.py
    participant LLM as OpenAI Auto-Healer

    User->>Bat: Double-clicks start.bat
    Bat->>Sup: Launches Supervisor process
    Sup->>Core: Launches UGI Core process
    Note over Core: Normal Operation...
    
    alt Unexpected Crash / Exception
        Core--xSup: Process exits (non-zero code)
        Sup->>Sup: Captures error.log & traceback
        Sup->>LLM: Requests targeted bug fix for faulty file
        LLM-->>Sup: Returns patched Python code
        Sup->>Core: Overwrites bug & relaunches within 5s
        Note over Core: Restored & Online!
    else Clean User Shutdown
        User->>Core: Closes application / Tray Exit
        Core->>Sup: Clean exit code 0
        Sup->>User: Graceful shutdown
    end
```
