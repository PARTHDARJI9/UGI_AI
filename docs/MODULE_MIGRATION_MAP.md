# UGI AI - Module Migration & Compatibility Map (Phase 1)

This document provides a complete mapping of all modules refactored, consolidated, and aliased during Phase 1.

---

## 1. Agent System Consolidation

| Original Location | New Canonical Location | Compatibility Wrapper | Status |
| :--- | :--- | :--- | :--- |
| `core/agent/agent_manager.py` | `core/agents/agent_manager.py` | `core/agent/agent_manager.py` | Consolidated |
| `core/agent/agent_prompts.py` | `core/agents/agent_prompts.py` | `core/agent/agent_prompts.py` | Consolidated |
| `core/agent/agent_tools.py` | `core/agents/agent_tools.py` | `core/agent/agent_tools.py` | Consolidated |
| `core/agent/pc_tools.py` | `core/agents/pc_tools.py` | `core/agent/pc_tools.py` | Consolidated |
| `core/agents/base_agent.py` | `core/agents/base_agent.py` | N/A | Active (Canonical) |
| `core/agents/planner_agent.py` | `core/agents/planner_agent.py` | N/A | Active (Canonical) |
| `core/agents/researcher_agent.py` | `core/agents/researcher_agent.py` | N/A | Active (Canonical) |
| `core/agents/executor_agent.py` | `core/agents/executor_agent.py` | N/A | Active (Canonical) |
| `core/agents/vision_agent.py` | `core/agents/vision_agent.py` | N/A | Active (Canonical) |
| `core/agents/verification_agent.py` | `core/agents/verification_agent.py` | N/A | Updated to use unified `VerificationService` |

**Reason for Migration:**  
Previously, the agent system was fragmented across singular `core/agent/` (legacy ReAct loop and tool definitions) and plural `core/agents/` (multi-agent architecture). Both have been consolidated into `core/agents/` with dynamic tool schema generation and unified agent exports in `core/agents/__init__.py`. `core/agent/` serves as a clean 100% backward-compatible wrapper.

---

## 2. Voice & TTS System Consolidation

| Original Location | New Canonical Location | Compatibility Wrapper | Status |
| :--- | :--- | :--- | :--- |
| `voice/tts_engine.py` (root) | `core/voice/tts_engine.py` | `voice/tts_engine.py` | Consolidated |
| `core/voice/tts_engine.py` | `core/voice/tts_engine.py` | N/A | Merged both `StreamingTTS` and `TTSEngine` |
| `core/voice/stt_engine.py` | `core/voice/stt_engine.py` | N/A | Active |
| `core/voice/voice_coordinator.py` | `core/voice/voice_coordinator.py` | N/A | Active |
| `core/voice/voice_biometrics.py` | `core/voice/voice_biometrics.py` | N/A | Active |
| `core/voice/livekit_agent.py` | `core/voice/livekit_agent.py` | N/A | Active |

**Reason for Migration:**  
Two conflicting `tts_engine.py` files existed simultaneously (`voice/tts_engine.py` with `StreamingTTS` / `SentenceBuffer` and `core/voice/tts_engine.py` with async `TTSEngine`). They have been merged into `core/voice/tts_engine.py`. Root `voice/tts_engine.py` now cleanly re-exports the unified engine for backward compatibility.

---

## 3. Security System Consolidation

| Original Location | New Canonical Location | Compatibility Wrapper | Status |
| :--- | :--- | :--- | :--- |
| `security/auth_manager.py` | `core/security/auth_manager.py` | `security/auth_manager.py` | Consolidated |
| `security/sentry_mode.py` | `core/security/sentry_mode.py` | `security/sentry_mode.py` | Consolidated |
| `security/vault.py` | `core/security/vault.py` | `security/vault.py` | Consolidated |
| `core/security/security_manager.py` | `core/security/security_manager.py` | N/A | Active (Canonical) |
| `core/security/approval_dialog.py` | `core/security/approval_dialog.py` | N/A | Active (Canonical) |
| `core/security/emergency_stop.py` | `core/security/emergency_stop.py` | N/A | Active (Canonical) |
| `core/security/cloud_alerts.py` | `core/security/cloud_alerts.py` | N/A | Active (Canonical) |

**Reason for Migration:**  
The security subsystem was split between the root `security/` folder (authentication, sentry mode, encryption vault) and `core/security/` (permission checks, approval dialog, emergency stop). All security services now reside in `core/security/` with unified exports in `core/security/__init__.py`. Root `security/` provides zero-breakage re-export wrappers.

---

## 4. Verification System Consolidation

| Original Location | New Canonical Location | Compatibility Wrapper | Status |
| :--- | :--- | :--- | :--- |
| `core/verification/verification_agent.py` | `core/verification/verification_service.py` | `core/verification/verification_agent.py` | Consolidated |
| `core/agents/verification_agent.py` | `core/agents/verification_agent.py` | N/A | Updated to delegate to `VerificationService` |

**Reason for Migration:**  
Eliminated ambiguous naming between the tool-level `VerificationAgent` and the multi-agent `VerificationAgent(BaseAgent)`. Created `core/verification/verification_service.py` as the central engine for action checks, heuristics, goal validation, and Markdown report generation.

---

## 5. Plugin Architecture Consolidation

| Original Location | New Canonical Location | Compatibility Wrapper | Status |
| :--- | :--- | :--- | :--- |
| `plugins/home_assistant_plugin.py` | `plugins/home_assistant/` (`main.py` + `manifest.json`) | `plugins/home_assistant_plugin.py` | Standardized |
| `plugins/weather_plugin/` | `plugins/weather_plugin/` | N/A | Active (Standard Folder) |
| `core/plugins/plugin_manager.py` | `core/plugins/plugin_manager.py` | N/A | Enhanced with registry & validation |

**Reason for Migration:**  
`home_assistant_plugin.py` was a loose file that bypassed the dynamic plugin manifest loader. It has been structured into a standard folder plugin with `manifest.json` and permissions, while maintaining `plugins/home_assistant_plugin.py` for direct import compatibility.

---

## 6. API Architecture Consolidation

| Original Location | New Canonical Location | Compatibility Wrapper | Status |
| :--- | :--- | :--- | :--- |
| `api/mobile_server.py` (legacy stub) | `mobile/server.py` | `api/mobile_server.py` | Bridged |
| N/A | `api/gateway.py` | N/A | Created (Unified API Gateway) |
| `admin_panel/server.py` | `admin_panel/server.py` | Mountable on `/admin` | Active |
| `api/pc_control_api.py` | `api/pc_control_api.py` | N/A | Active |

**Reason for Migration:**  
`api/mobile_server.py` was an obsolete 170-line prototype while `mobile/server.py` was the real full-featured server. `api/mobile_server.py` was updated to bridge directly to `mobile.server`, and `api/gateway.py` was created to provide a centralized gateway for mounting all subsystem routers.

