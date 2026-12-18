# UGI_AI Project Structure

This document outlines the core source code structure of the UGI_AI project, excluding build artifacts, caches, and large data folders.

```text
UGI_AI/
├── admin_panel
│   ├── static
│   │   ├── favicon.svg
│   │   ├── icons.svg
│   │   └── index.html
│   ├── __init__.py
│   ├── server.py
│   └── window.py
├── api
│   ├── mobile_server.py
│   └── pc_control_api.py
├── automation
│   ├── __init__.py
│   ├── browser_assistant.py
│   ├── notifier.py
│   ├── pc_control.py
│   ├── routines.py
│   ├── system_events.py
│   └── workflow_manager.py
├── config
│   ├── __init__.py
│   └── settings.py
├── core
│   ├── agent
│   │   ├── agent_manager.py
│   │   ├── agent_prompts.py
│   │   └── agent_tools.py
│   ├── agents
│   │   ├── __init__.py
│   │   ├── base_agent.py
│   │   ├── executor_agent.py
│   │   ├── planner_agent.py
│   │   ├── researcher_agent.py
│   │   ├── verification_agent.py
│   │   └── vision_agent.py
│   ├── ai_engine
│   │   ├── __init__.py
│   │   ├── ai_engine.py
│   │   ├── command_router.py
│   │   └── routine_predictor.py
│   ├── cloud
│   │   ├── __init__.py
│   │   ├── client.py
│   │   └── sync.py
│   ├── coding_assistant
│   │   ├── analyzer.py
│   │   ├── generator.py
│   │   └── git_tools.py
│   ├── communication
│   │   ├── email_sender.py
│   │   ├── notifier.py
│   │   ├── telegram_controller.py
│   │   ├── webhook.py
│   │   └── whatsapp_sender.py
│   ├── context_engine
│   │   ├── __init__.py
│   │   └── context_engine.py
│   ├── file_intelligence
│   │   ├── auto_organizer.py
│   │   ├── duplicate_finder.py
│   │   └── file_search.py
│   ├── intent_engine
│   │   ├── engine.py
│   │   ├── handler.py
│   │   └── intents.json
│   ├── knowledge_graph
│   │   ├── analyzer.py
│   │   ├── generate_graph.py
│   │   ├── graph_builder.py
│   │   ├── route_analyzer.py
│   │   ├── schema_viewer.py
│   │   └── visualizer.py
│   ├── memory
│   │   └── summarizer.py
│   ├── mission_system
│   │   ├── __init__.py
│   │   └── mission_manager.py
│   ├── model_router
│   │   ├── __init__.py
│   │   └── router.py
│   ├── monitoring
│   │   └── system_monitor.py
│   ├── orchestration
│   │   ├── event_bus.py
│   │   ├── job_manager.py
│   │   ├── models.py
│   │   ├── module_dispatcher.py
│   │   ├── task_queue.py
│   │   └── workflow_coordinator.py
│   ├── personality
│   │   └── personality_engine.py
│   ├── pipeline
│   │   ├── __init__.py
│   │   ├── audio_queue.py
│   │   ├── pipeline_manager.py
│   │   └── state_manager.py
│   ├── plugins
│   │   ├── plugin_api.py
│   │   ├── plugin_installer.py
│   │   ├── plugin_manager.py
│   │   └── plugin_store.py
│   ├── scheduler
│   │   └── reminder_system.py
│   ├── security
│   │   ├── approval_dialog.py
│   │   ├── cloud_alerts.py
│   │   ├── emergency_stop.py
│   │   └── security_manager.py
│   ├── tool_manager
│   │   ├── __init__.py
│   │   ├── manager.py
│   │   ├── mcp_client.py
│   │   └── permission_system.py
│   ├── tools
│   │   ├── pdf_compiler.py
│   │   └── ppt_exporter.py
│   ├── utils
│   │   ├── __init__.py
│   │   ├── memory_manager.py
│   │   ├── profiler.py
│   │   └── startup_profiler.py
│   ├── verification
│   │   ├── __init__.py
│   │   └── verification_agent.py
│   ├── vision
│   │   ├── face_security.py
│   │   ├── object_detector.py
│   │   ├── posture_monitor.py
│   │   ├── proactive_observer.py
│   │   ├── screen_reader.py
│   │   └── webcam_reader.py
│   ├── voice
│   │   ├── livekit_agent.py
│   │   ├── stt_engine.py
│   │   ├── tts_engine.py
│   │   ├── voice_biometrics.py
│   │   └── voice_coordinator.py
│   ├── wakeword
│   │   ├── __init__.py
│   │   ├── wakeword_engine.py
│   │   └── ww_temp.wav
│   ├── __init__.py
│   ├── config.py
│   ├── orchestrator.py
│   └── shutdown_manager.py
├── database
│   ├── ugi_memory.db
│   └── ugi_memory_encrypted.db
├── digital_human
│   ├── css
│   │   ├── center.css
│   │   └── style.css
│   ├── faces
│   ├── intruder_logs
│   ├── js
│   │   ├── AnimationManager.js
│   │   ├── AvatarManager.js
│   │   ├── EmotionEngine.js
│   │   ├── LipSyncEngine.js
│   │   ├── main.js
│   │   └── mobile_app.js
│   ├── ugi_vectordb
│   │   ├── 2b2f1e33-e9ee-4406-8612-08fcb2a71210
│   │   │   ├── data_level0.bin
│   │   │   ├── header.bin
│   │   │   ├── length.bin
│   │   │   └── link_lists.bin
│   │   └── chroma.sqlite3
│   ├── center.html
│   ├── index.html
│   ├── inspect_glb.py
│   ├── memory_manager.py
│   ├── mobile.html
│   ├── multi_agent.py
│   ├── plugin_manager.py
│   ├── semantic_memory.py
│   ├── server.py
│   ├── start.bat
│   ├── ugi_memory.db
│   └── vision_manager.py
├── docs
│   ├── FOLDER_STRUCTURE.md
│   ├── KNOWN_ISSUES.md
│   ├── MODULE_MIGRATION_MAP.md
│   └── REFACTORING_CHANGELOG.md
├── frontend
│   ├── public
│   │   ├── favicon.svg
│   │   └── icons.svg
│   ├── src
│   │   ├── components
│   │   │   ├── ActivityTimeline.tsx
│   │   │   ├── AICore3D.tsx
│   │   │   ├── ChatPanel.tsx
│   │   │   ├── GuardianPanel.tsx
│   │   │   ├── MissionControl.tsx
│   │   │   ├── NeuralMap.tsx
│   │   │   ├── SettingsModal.tsx
│   │   │   ├── SystemPanel.tsx
│   │   │   ├── TaskDetailModal.tsx
│   │   │   ├── TopBar.tsx
│   │   │   └── VoiceWaveform.tsx
│   │   ├── hooks
│   │   │   ├── useSystemMetrics.ts
│   │   │   └── useWebSocket.ts
│   │   ├── store
│   │   │   └── uiStore.ts
│   │   ├── utils
│   │   │   └── api.ts
│   │   ├── App.css
│   │   ├── App.tsx
│   │   ├── index.css
│   │   └── main.tsx
│   ├── .gitignore
│   ├── .oxlintrc.json
│   ├── index.html
│   ├── package-lock.json
│   ├── package.json
│   ├── postcss.config.js
│   ├── README.md
│   ├── tailwind.config.js
│   ├── tsconfig.app.json
│   ├── tsconfig.json
│   ├── tsconfig.node.json
│   └── vite.config.ts
├── knowledge_base
│   └── chroma_db
│       └── chroma.sqlite3
├── memory
│   ├── __init__.py
│   ├── db_manager.py
│   ├── document_parsers.py
│   ├── knowledge_manager.py
│   ├── memory_engine.py
│   ├── memory_intelligence.py
│   ├── text_splitter.py
│   └── ugi_memory.db
├── mobile
│   ├── static
│   │   ├── add_animations.py
│   │   ├── app.js
│   │   ├── index.html
│   │   ├── manifest.json
│   │   ├── style.css
│   │   └── sw.js
│   ├── __init__.py
│   ├── dependencies.py
│   ├── server.py
│   └── system_monitor.py
├── plugins
│   ├── weather_plugin
│   │   ├── main.py
│   │   └── manifest.json
│   └── home_assistant_plugin.py
├── security
│   ├── __init__.py
│   ├── auth_manager.py
│   ├── sentry_mode.py
│   └── vault.py
├── startup
│   ├── __init__.py
│   └── windows_startup.py
├── ugi_mobile
│   ├── android
│   │   ├── app
│   │   │   ├── src
│   │   │   │   ├── debug
│   │   │   │   │   └── AndroidManifest.xml
│   │   │   │   ├── main
│   │   │   │   │   ├── java
│   │   │   │   │   │   └── io
│   │   │   │   │   │       └── flutter
│   │   │   │   │   │           └── plugins
│   │   │   │   │   │               └── GeneratedPluginRegistrant.java
│   │   │   │   │   ├── kotlin
│   │   │   │   │   │   └── com
│   │   │   │   │   │       └── ugi
│   │   │   │   │   │           └── ai
│   │   │   │   │   │               └── ugi_mobile
│   │   │   │   │   │                   └── MainActivity.kt
│   │   │   │   │   ├── res
│   │   │   │   │   │   ├── drawable
│   │   │   │   │   │   │   └── launch_background.xml
│   │   │   │   │   │   ├── drawable-v21
│   │   │   │   │   │   │   └── launch_background.xml
│   │   │   │   │   │   ├── mipmap-hdpi
│   │   │   │   │   │   │   └── ic_launcher.png
│   │   │   │   │   │   ├── mipmap-mdpi
│   │   │   │   │   │   │   └── ic_launcher.png
│   │   │   │   │   │   ├── mipmap-xhdpi
│   │   │   │   │   │   │   └── ic_launcher.png
│   │   │   │   │   │   ├── mipmap-xxhdpi
│   │   │   │   │   │   │   └── ic_launcher.png
│   │   │   │   │   │   ├── mipmap-xxxhdpi
│   │   │   │   │   │   │   └── ic_launcher.png
│   │   │   │   │   │   ├── values
│   │   │   │   │   │   │   └── styles.xml
│   │   │   │   │   │   └── values-night
│   │   │   │   │   │       └── styles.xml
│   │   │   │   │   └── AndroidManifest.xml
│   │   │   │   └── profile
│   │   │   │       └── AndroidManifest.xml
│   │   │   └── build.gradle.kts
│   │   ├── gradle
│   │   │   └── wrapper
│   │   │       ├── gradle-wrapper.jar
│   │   │       └── gradle-wrapper.properties
│   │   ├── .gitignore
│   │   ├── build.gradle.kts
│   │   ├── gradle.properties
│   │   ├── gradlew
│   │   ├── gradlew.bat
│   │   ├── local.properties
│   │   ├── settings.gradle.kts
│   │   └── ugi_mobile_android.iml
│   ├── lib
│   │   ├── agents
│   │   │   ├── agent_router.dart
│   │   │   ├── automation_agent.dart
│   │   │   ├── base_agent.dart
│   │   │   ├── coding_agent.dart
│   │   │   ├── executive_agent.dart
│   │   │   ├── file_agent.dart
│   │   │   ├── memory_agent.dart
│   │   │   ├── planning_agent.dart
│   │   │   ├── research_agent.dart
│   │   │   └── vision_agent.dart
│   │   ├── core
│   │   │   ├── constants
│   │   │   │   └── ugi_constants.dart
│   │   │   ├── models
│   │   │   │   ├── agent_message.dart
│   │   │   │   ├── device_telemetry.dart
│   │   │   │   ├── memory_item.dart
│   │   │   │   ├── note_item.dart
│   │   │   │   ├── plan_mission.dart
│   │   │   │   └── task_item.dart
│   │   │   ├── theme
│   │   │   │   └── ugi_theme.dart
│   │   │   ├── context_engine.dart
│   │   │   ├── intent_engine.dart
│   │   │   ├── planner_engine.dart
│   │   │   └── ugi_core.dart
│   │   ├── presentation
│   │   │   ├── screens
│   │   │   │   ├── agent_center_screen.dart
│   │   │   │   ├── automation_screen.dart
│   │   │   │   ├── dashboard_screen.dart
│   │   │   │   ├── developer_diagnostics_screen.dart
│   │   │   │   ├── knowledge_hub_screen.dart
│   │   │   │   ├── memory_vault_screen.dart
│   │   │   │   ├── pc_control_screen.dart
│   │   │   │   ├── security_screen.dart
│   │   │   │   ├── smart_notes_screen.dart
│   │   │   │   ├── smart_planner_screen.dart
│   │   │   │   ├── tasks_reminders_screen.dart
│   │   │   │   ├── vision_screen.dart
│   │   │   │   └── voice_screen.dart
│   │   │   └── widgets
│   │   │       ├── agent_thought_stream.dart
│   │   │       ├── digital_human_avatar.dart
│   │   │       ├── glass_card.dart
│   │   │       ├── holographic_orb.dart
│   │   │       ├── jarvis_app_bar.dart
│   │   │       ├── quick_action_bar.dart
│   │   │       └── voice_waveform_hud.dart
│   │   ├── services
│   │   │   ├── automation_service.dart
│   │   │   ├── device_intelligence_service.dart
│   │   │   ├── file_transfer_service.dart
│   │   │   ├── github_service.dart
│   │   │   ├── knowledge_service.dart
│   │   │   ├── memory_vault_service.dart
│   │   │   ├── notes_service.dart
│   │   │   ├── pc_connection_service.dart
│   │   │   ├── proactive_assistant_service.dart
│   │   │   ├── security_service.dart
│   │   │   ├── task_reminder_service.dart
│   │   │   ├── vision_service.dart
│   │   │   └── voice_service.dart
│   │   └── main.dart
│   ├── test
│   │   └── widget_test.dart
│   ├── .flutter-plugins-dependencies
│   ├── .gitignore
│   ├── .metadata
│   ├── analysis_options.yaml
│   ├── pubspec.lock
│   ├── pubspec.yaml
│   ├── README.md
│   └── ugi_mobile.iml
├── ui
│   ├── dashboard
│   │   ├── app.js
│   │   ├── index.html
│   │   ├── qrcode.min.js
│   │   ├── script.js
│   │   ├── style.css
│   │   └── ugi_orb.html
│   ├── friday_web_ui
│   │   └── index.html
│   ├── __init__.py
│   ├── dashboard_window.py
│   ├── digital_human.py
│   ├── digital_human_engine.py
│   ├── digital_human_web.py
│   ├── hologram_engine.py
│   ├── holographic_orb.py
│   ├── hotkey_manager.py
│   ├── lock_screen.py
│   ├── main_window.py
│   ├── orb_indicator.py
│   ├── password_dialog.py
│   ├── settings_dialog.py
│   ├── text_command_dialog.py
│   └── tray_manager.py
├── voice
│   ├── __init__.py
│   ├── stt_temp.wav
│   └── tts_engine.py
├── .env
├── .gitignore
├── agent_daemon.py
├── AI_CONTEXT.md
├── ARCHITECTURE.md
├── create_shortcut.py
├── ding.wav
├── launch_ugi.py
├── loading.mp3
├── main.py
├── openapi.json
├── PROJECT_AUDIT.md
├── PROJECT_STRUCTURE.md
├── PROJECT_TODO.md
├── README.md
├── ready.mp3
├── register_voice.py
├── requirements.txt
├── ROADMAP.md
├── start.bat
├── start_hidden.vbs
├── start_ugi.bat
├── test_verification.py
├── trigger_ugi.pyw
├── UGI_AI_PROJECT_FULL_DETAILS.txt
├── ugi_supervisor.py
└── verify_system.py
```
