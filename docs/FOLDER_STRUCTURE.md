# UGI AI - Clean Architecture Folder Structure (Phase 1 Refactored)

This document represents the definitive, refactored project structure of **UGI AI (Ultimate Gujarati Intelligence)**.
Redundant duplicate folders (`core/agent/` vs `core/agents/`, root `voice/` vs `core/voice/`, root `security/` vs `core/security/`, and `api/` vs `mobile/`) have been consolidated into unified, domain-driven packages while maintaining 100% backward compatibility via lightweight re-export wrappers.

```text
UGI_AI/
│
├── core/                               --> Central Brain & Kernel
│   ├── orchestrator.py                 --> Central AI Controller & Job Manager
│   ├── shutdown_manager.py             --> Graceful process termination handler
│   ├── config.py                       --> Core runtime config access
│   │
│   ├── agents/                         --> Unified Multi-Agent Architecture (CONSOLIDATED)
│   │   ├── __init__.py                 --> Package exports for all agents & tools
│   │   ├── base_agent.py               --> BaseAgent with dynamic tool schema generation
│   │   ├── agent_manager.py            --> Centralized AgentManager ReAct execution loop
│   │   ├── planner_agent.py            --> Task breakdown & Mission planning
│   │   ├── researcher_agent.py         --> Web search & online data gathering
│   │   ├── executor_agent.py           --> PC control & tool execution
│   │   ├── vision_agent.py             --> Screen/webcam analysis
│   │   ├── verification_agent.py       --> Autonomous verification & diagnostic feedback
│   │   ├── agent_prompts.py            --> Gujarati / English system prompts
│   │   ├── agent_tools.py              --> Registered system & memory tools
│   │   └── pc_tools.py                 --> Verified PC automation tools
│   │
│   ├── agent/                          --> Compatibility Re-export Layer (Legacy Wrapper)
│   │   ├── __init__.py                 --> Re-exports all from core.agents
│   │   ├── agent_manager.py            --> Re-exports core.agents.agent_manager
│   │   ├── agent_prompts.py            --> Re-exports core.agents.agent_prompts
│   │   ├── agent_tools.py              --> Re-exports core.agents.agent_tools
│   │   └── pc_tools.py                 --> Re-exports core.agents.pc_tools
│   │
│   ├── voice/                          --> Unified Voice Architecture (CONSOLIDATED)
│   │   ├── __init__.py                 --> STT, TTS, Coordinator, Biometrics exports
│   │   ├── tts_engine.py               --> StreamingTTS, SentenceBuffer, & async TTSEngine
│   │   ├── stt_engine.py               --> Faster-Whisper & Vosk speech recognizer
│   │   ├── voice_coordinator.py        --> Microphone capture, turn taking, barge-in
│   │   ├── voice_biometrics.py         --> Speaker verification (VoiceAuthenticator)
│   │   └── livekit_agent.py            --> F.R.I.D.A.Y. Real-Time WebRTC voice agent
│   │
│   ├── security/                       --> Unified Security Architecture (CONSOLIDATED)
│   │   ├── __init__.py                 --> Package exports for security services
│   │   ├── security_manager.py         --> Admin mode & command blacklist enforcement
│   │   ├── auth_manager.py             --> JWT token creation & authentication
│   │   ├── sentry_mode.py              --> Face recognition & intruder auto-lock
│   │   ├── vault.py                    --> PBKDF2HMAC AES-256 encrypted secrets vault
│   │   ├── emergency_stop.py           --> Global killswitch (Ctrl+Alt+Space)
│   │   ├── approval_dialog.py          --> PySide6 confirmation dialog for risky tasks
│   │   └── cloud_alerts.py             --> Push alerts for security violations
│   │
│   ├── verification/                   --> Unified Verification Architecture (CONSOLIDATED)
│   │   ├── __init__.py                 --> VerificationService & VerificationAgent exports
│   │   ├── verification_service.py     --> Centralized action/goal verification & reporting
│   │   └── verification_agent.py       --> Agent compatibility layer connecting to service
│   │
│   ├── plugins/                        --> Plugin Engine & Lifecycle (CONSOLIDATED)
│   │   ├── __init__.py                 --> Package exports for plugin subsystem
│   │   ├── plugin_api.py               --> UGIPlugin base class & permissions
│   │   ├── plugin_manager.py           --> Plugin discovery, registry, lifecycle hooks
│   │   ├── plugin_installer.py         --> Dynamic plugin installer
│   │   └── plugin_store.py             --> Local plugin catalog
│   │
│   ├── ai_engine/                      --> AI Generation Engine
│   │   ├── ai_engine.py                --> LLM client interface (OpenAI, Anthropic, Ollama)
│   │   ├── command_router.py           --> Fast instant Gujarati/English intent router
│   │   └── routine_predictor.py        --> Predictive workflow suggestions
│   │
│   ├── context_engine/                 --> Context Assembly
│   │   └── context_engine.py           --> Context builder from Memory, Screen, & State
│   │
│   ├── model_router/                   --> Dynamic Model Selection
│   │   └── router.py                   --> Routes between Fast, Slow, and Vision models
│   │
│   ├── mission_system/                 --> Multi-Step Goals
│   │   └── mission_manager.py          --> Mission tracking & persistent task state
│   │
│   ├── tool_manager/                   --> Central Tool Registry
│   │   ├── manager.py                  --> Central tool catalog & executor
│   │   ├── permission_system.py        --> 4-tier risk classification (Low, Med, High, Crit)
│   │   └── mcp_client.py               --> Model Context Protocol (MCP) client
│   │
│   ├── orchestration/                  --> Event & Task Processing
│   │   ├── event_bus.py                --> Pub-sub asynchronous event bus
│   │   ├── task_queue.py               --> Priority task queue
│   │   ├── job_manager.py              --> Background worker thread manager
│   │   ├── module_dispatcher.py        --> Cross-module RPC dispatcher
│   │   ├── workflow_coordinator.py     --> Multi-step workflow runner
│   │   └── models.py                   --> Task & Event data classes
│   │
│   ├── pipeline/                       --> Audio & State Pipeline
│   │   ├── pipeline_manager.py         --> Audio pipeline orchestrator
│   │   ├── audio_queue.py              --> Thread-safe audio output queue
│   │   └── state_manager.py            --> Assistant state (Listening, Processing, Speaking)
│   │
│   ├── vision/                         --> Vision & Screen Intelligence
│   │   ├── screen_reader.py            --> MSS + EasyOCR screen parsing & ghosting
│   │   ├── webcam_reader.py            --> OpenCV webcam frame capture
│   │   ├── face_security.py            --> Face verification & intruder detection
│   │   ├── object_detector.py          --> Live object detection
│   │   ├── posture_monitor.py          --> Ergonomic posture checker
│   │   └── proactive_observer.py       --> Autonomous screen error detection every 60s
│   │
│   ├── file_intelligence/              --> Local File Management
│   │   ├── auto_organizer.py           --> Desktop/Downloads folder clean-up
│   │   ├── duplicate_finder.py         --> File deduplication engine
│   │   └── file_search.py              --> High-speed local file finder
│   │
│   ├── coding_assistant/               --> Developer Tools
│   │   ├── analyzer.py                 --> Code bug & quality analysis
│   │   ├── generator.py                --> Code synthesis
│   │   └── git_tools.py                --> Git automation
│   │
│   ├── communication/                  --> Remote Messaging
│   │   ├── telegram_controller.py      --> Telegram bot remote PC controller
│   │   ├── whatsapp_sender.py          --> WhatsApp message sender
│   │   ├── email_sender.py             --> SMTP email dispatcher
│   │   └── webhook.py                  --> Webhook integration
│   │
│   ├── monitoring/                     --> Hardware & Health
│   │   └── system_monitor.py           --> CPU, RAM, Disk, Battery telemetry
│   │
│   ├── scheduler/                      --> Alarms & Reminders
│   │   └── reminder_system.py          --> Time-based scheduling
│   │
│   ├── personality/                    --> Behavioral Engine
│   │   └── personality_engine.py       --> Polite Gujarati/English response style
│   │
│   ├── wakeword/                       --> Wake Word Engine
│   │   └── wakeword_engine.py          --> OpenWakeWord "Hey Jarvis" detector
│   │
│   ├── tools/                          --> Compilers & Exporters
│   │   ├── pdf_compiler.py             --> Report PDF compiler
│   │   └── ppt_exporter.py             --> PowerPoint presentation builder
│   │
│   └── utils/                          --> Core Utilities
│       ├── memory_manager.py           --> RAM & resource optimization
│       ├── port_manager.py             --> Auto-free ports (5000, 8000, 8085)
│       ├── profiler.py                 --> Performance profiling
│       └── startup_profiler.py         --> Boot time optimization
│
├── api/                                --> Central API Layer (CONSOLIDATED)
│   ├── __init__.py                     --> API package exports
│   ├── gateway.py                      --> Centralized FastAPI Gateway factory
│   ├── mobile_server.py                --> Mobile server bridge & launcher
│   └── pc_control_api.py               --> Direct PC control REST endpoints
│
├── admin_panel/                        --> Web Admin Panel (Port 5000)
│   ├── server.py                       --> FastAPI admin_router & WebSocket endpoints
│   ├── window.py                       --> PySide6 desktop launcher for admin panel
│   └── static/                         --> HTML, CSS, JavaScript, & Icons assets
│
├── mobile/                             --> Mobile Application Server (Port 8000)
│   ├── server.py                       --> Full mobile backend (WebSocket, Auth, Touch)
│   ├── dependencies.py                 --> JWT & token validation dependencies
│   ├── system_monitor.py               --> System statistics for mobile clients
│   └── static/                         --> Mobile web fallback assets
│
├── plugins/                            --> Discovered Plugins Directory
│   ├── home_assistant/                 --> Standardized Home Assistant plugin
│   │   ├── manifest.json               --> Plugin metadata & permissions
│   │   └── main.py                     --> Plugin logic (HomeAssistantPlugin)
│   ├── weather_plugin/                 --> Weather plugin
│   │   ├── manifest.json               --> Plugin metadata & permissions
│   │   └── main.py                     --> Plugin logic (WeatherPlugin)
│   └── home_assistant_plugin.py        --> Compatibility wrapper for legacy imports
│
├── security/                           --> Root Security Compatibility Layer
│   ├── __init__.py                     --> Re-exports all from core.security
│   ├── auth_manager.py                 --> Re-exports core.security.auth_manager
│   ├── sentry_mode.py                  --> Re-exports core.security.sentry_mode
│   └── vault.py                        --> Re-exports core.security.vault
│
├── voice/                              --> Root Voice Compatibility Layer
│   ├── __init__.py                     --> Root voice package
│   ├── tts_engine.py                   --> Re-exports core.voice.tts_engine
│   └── stt_temp.wav                    --> Temporary audio buffer
│
├── memory/                             --> Context & Storage Engine
│   ├── db_manager.py                   --> SQLite PBKDF2HMAC AES-256 encrypted manager
│   ├── memory_engine.py                --> Short, Project, & Long-Term memory
│   ├── knowledge_manager.py            --> ChromaDB vector store synchronization
│   ├── memory_intelligence.py          --> Memory ranking & summarization
│   ├── document_parsers.py             --> Document readers (PDF/DOCX/TXT)
│   └── text_splitter.py                --> Chunking for vector embeddings
│
├── digital_human/                      --> 3D Avatar & Visual Experience (Port 8085)
│   ├── server.py                       --> Dedicated HTTP server for 3D engine
│   ├── center.html / index.html        --> Three.js WebGL 3D rendering canvas
│   ├── mobile.html                     --> Mobile responsive avatar view
│   ├── vision_manager.py               --> Visual interaction controller
│   ├── plugin_manager.py               --> Avatar command dispatcher
│   ├── semantic_memory.py              --> Semantic memory bridge
│   └── assets/ js/ css/ faces/         --> 3D VRM models and client scripts
│
├── ui/                                 --> PySide6 Desktop GUI Framework
│   ├── main_window.py                  --> Main translucent glassmorphism window
│   ├── dashboard_window.py             --> Native system dashboard window
│   ├── holographic_orb.py              --> Holographic orb visualizer
│   ├── orb_indicator.py                --> System state indicator orb
│   ├── lock_screen.py                  --> Workstation lock screen
│   ├── password_dialog.py              --> Authentication PIN/Password dialog
│   ├── text_command_dialog.py          --> Manual text prompt input dialog
│   ├── settings_dialog.py              --> System configuration dialog
│   ├── hotkey_manager.py               --> Global keyboard shortcut listener
│   ├── tray_manager.py                 --> Windows system tray icon
│   └── dashboard/                      --> Embedded local web dashboard assets
│
├── ugi_mobile/                         --> Flutter Android Mobile Application Client
│   ├── pubspec.yaml                    --> Flutter packages & dependencies
│   ├── lib/                            --> Flutter UI & WebSocket client code
│   └── android/                        --> Native Android manifest & build config
│
├── frontend/                           --> Vite + React + Tailwind Modern Dashboard
│   ├── package.json                    --> Modern frontend configuration
│   ├── vite.config.ts                  --> Vite build config
│   └── src/                            --> React components and state stores
│
├── automation/                         --> Low-Level Automation
│   ├── pc_control.py                   --> PyAutoGUI mouse/keyboard and window controls
│   ├── browser_assistant.py            --> Selenium Chrome automation
│   ├── notifier.py                     --> Windows 10/11 native toast notifications
│   ├── routines.py                     --> Scheduled automated workflows
│   ├── system_events.py                --> Hardware and OS event monitor
│   └── workflow_manager.py             --> Custom user workflow executor
│
├── database/                           --> Relational Encrypted Storage
│   └── ugi_memory_encrypted.db         --> Active encrypted database file
│
├── knowledge_base/                     --> Vector Storage
│   └── chroma_db/                      --> ChromaDB local persistent directory
│
├── config/                             --> Application Configuration
│   └── settings.py                     --> Central settings loader (.env, paths, models)
│
├── assets/                             --> Media Assets
│   ├── ugi_logo.ico                    --> Application icon
│   ├── avatar_base.png                 --> 2D avatar graphic
│   └── *.glb / *.vrm                   --> 3D model files & character meshes
│
├── workspace/                          --> Generated Artifacts
│   ├── presentations/                  --> Output slides & presentations
│   └── reports/                        --> Output evaluation reports
│
├── logs/                               --> Runtime Logs
│   ├── app.log                         --> Application activity log
│   ├── error.log                       --> System error log
│   └── logger.py                       --> Centralized color logger
│
├── docs/                               --> System Documentation
│   ├── FOLDER_STRUCTURE.md             --> This file
│   ├── MODULE_MIGRATION_MAP.md         --> Module migration & compatibility map
│   ├── REFACTORING_CHANGELOG.md        --> Detailed record of changes
│   └── KNOWN_ISSUES.md                 --> Known issues and mitigation steps
│
├── start.bat                           --> Primary launcher with Supervisor & auto-healing
├── start_ugi.bat                       --> Direct application launcher
├── start_hidden.vbs                    --> Silent background launcher
├── trigger_ugi.pyw                     --> Global hotkey wake-up trigger
├── create_shortcut.py                  --> Desktop shortcut creator
├── ugi_supervisor.py                   --> Watchdog & LLM Auto-Healer process
├── launch_ugi.py                       --> Desktop GUI entry point
├── main.py                             --> Headless/CLI background daemon entry point
├── agent_daemon.py                     --> Autonomous background daemon
├── register_voice.py                   --> Voice biometrics registration utility
├── verify_system.py                    --> Official 7-system health check script
├── test_verification.py                --> End-to-end integration test
├── UGI_AI_PROJECT_FULL_DETAILS.txt     --> Comprehensive bilingual project overview
├── requirements.txt                    --> Python package dependencies
├── .env                                --> Secrets, model keys, and configuration
├── .gitignore                          --> Git ignore patterns
└── README.md                           --> Project overview and quickstart
```

