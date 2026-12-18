# UGI AI — Comprehensive Security Audit Report (Phase 2)

**Document Version:** 1.0.0  
**Audit Date:** November 2026  
**Target System:** UGI AI — Ultimate Gujarati Intelligence Desktop Assistant  
**Platforms:** Windows 10 / Windows 11  
**Classification:** Confidential / Internal Security Architecture  

---

## 1. Executive Summary

A comprehensive, deep-level security audit was conducted on the **UGI AI (Ultimate Gujarati Intelligence)** codebase following the completion of Phase 1 architectural consolidation. UGI AI is an agentic desktop AI assistant combining natural language processing (Gujarati, Hindi, English), computer vision, PC automation, tool execution, plugin subsystems, and remote control interfaces (FastAPI backend, Flutter mobile app, web admin dashboard).

The audit revealed that while foundational security concepts (such as an admin toggle, basic blacklist regexes, and a preliminary permission system) exist in fragments, **they are fragmented across competing modules, frequently bypassed, and lack robust boundary enforcement**. Critical vulnerabilities were identified that allow:
1. **Unauthenticated remote file system exfiltration and arbitrary file downloads** via open local network endpoints.
2. **Unvalidated source code overwrites** by an automated AI healing script (`ugi_supervisor.py`).
3. **Command injection and shell execution** via unsanitized parameters passed to `os.system` and `subprocess.Popen(..., shell=True)`.
4. **Complete authentication bypasses** in PC control APIs accepting arbitrary bearer tokens.
5. **In-process, un-sandboxed plugin and tool execution** with unrestricted host operating system access.
6. **Incomplete emergency stop handling** that terminates the parent process but leaves child processes and automation scripts running.

This document details the complete inventory of security mechanisms, attack vectors, direct execution paths, and architecture gaps identified across the system.

---

## 2. Component-by-Component Security Audit

### 2.1 Central Security Manager (`core/security/`)
* **Files Examined:** `core/security/security_manager.py`, `core/security/approval_dialog.py`, `core/security/auth_manager.py`, `core/security/emergency_stop.py`, `core/security/vault.py`
* **Current Mechanisms:**
  * `SecurityManager.check_command(command)` checks a blacklist (`["rm -rf", "format", "del /s", "mkfs"]`) and sensitive prefixes (`["del ", "rm ", "erase ", "format", "shutdown", "restart"]`).
  * If `admin_mode_enabled` is False, commands matching sensitive prefixes are blocked.
  * If `admin_mode_enabled` is True, it calls `ApprovalDialog.ask_approval(command)`.
* **Identified Vulnerabilities & Flaws:**
  1. **Trivial Filter Bypass:** `cmd_lower.startswith(...)` only matches exact leading strings. Prepending whitespace, command chaining (e.g., `echo ok && del file.txt`), running PowerShell cmdlets (e.g., `Remove-Item`, `Stop-Process`), executing scripts (e.g., `python -c ...`), or using encoded commands completely bypasses the check.
  2. **Admin Mode Hardcoded ON:** In `main.py` (line 77), `security_manager.set_admin_mode(True)` is executed unconditionally during system bootstrap. This disables the non-admin default-deny policy.
  3. **Disconnection from Agent Tool Execution:** The `BaseAgent` and `ToolManager` do not route tool calls through `SecurityManager.check_command()`. Instead, `ToolManager` consults an entirely separate `permission_system.py`.

---

### 2.2 Tool Execution & Permission System (`core/tool_manager/`)
* **Files Examined:** `core/tool_manager/manager.py`, `core/tool_manager/permission_system.py`, `core/tool_manager/mcp_client.py`, `core/agents/pc_tools.py`, `core/agents/agent_tools.py`
* **Current Mechanisms:**
  * `ToolRegistry` stores tools with a `risk_level` (`RiskLevel.SAFE`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`).
  * `PermissionSystem.requires_approval(risk_level)` checks if risk is HIGH or CRITICAL.
  * `request_sync_approval()` delegates approval to a registered UI bridge callback (`_bridge_callback`).
* **Identified Vulnerabilities & Flaws:**
  1. **Headless Execution Lock / Auto-Denial:** `_bridge_callback` is initialized as `None`. When tools are triggered without an active desktop UI bridge (e.g., API requests, voice commands, background scheduler), sensitive tools fail with an auto-reject log message.
  2. **Zero Process Isolation / Sandboxing:** When approved, `tool_manager.execute_tool()` invokes `func(**kwargs)` directly in-process. A compromised tool or malicious script has direct access to the entire Python runtime, memory, network, and file system.
  3. **No Execution Resource Limits:** Tools execute without execution timeouts, memory limits, or CPU throttling. A runaway tool can consume 100% CPU or freeze the application.
  4. **Tool Naming Inconsistencies:** Tools are registered with conflicting names between `pc_tools.py` and `agent_tools.py` (e.g., `open_app` vs. `open_application`), causing agent tool execution failures.

---

### 2.3 PC Automation & Shell Command Execution (`automation/`, `core/agents/pc_tools.py`)
* **Files Examined:** `automation/pc_control.py`, `core/agents/pc_tools.py`, `core/communication/telegram_controller.py`, `core/intent_engine/handler.py`
* **Current Mechanisms:**
  * `PCController` provides fast OS interactions (opening apps, volume adjustment, locking workstation, window control).
  * Web searches and YouTube launches use `subprocess.Popen(f'start "" "{url}"', shell=True)`.
* **Identified Vulnerabilities & Flaws:**
  1. **Shell Injection via URL/Parameters:** `subprocess.Popen(f'start "" "{url}"', shell=True)` and `subprocess.Popen(f'explorer "{base_dir}"', shell=True)` concatenate user inputs directly into the shell command string. If a query or target contains double quotes and shell metacharacters (`&`, `|`, `^`), arbitrary shell commands can be executed.
  2. **Missing `execute_system_command` Implementation:** Multiple core modules (`core/communication/telegram_controller.py`, `core/intent_engine/handler.py`, `api/pc_control_api.py`) invoke `PCController.execute_system_command(...)`, yet this method is not implemented on `PCController`, causing unhandled exceptions.
  3. **Bypass Sandbox Flag Abuse:** Callers pass `bypass_sandbox=True` directly from remote inputs (e.g., `/run <command>` in Telegram) without privilege checks or audit verification.

---

### 2.4 API & Remote Control Endpoints (`api/`, `mobile/`)
* **Files Examined:** `api/pc_control_api.py`, `api/gateway.py`, `mobile/server.py`
* **Current Mechanisms:**
  * FastAPI endpoints on port 8082 and dynamic ports (8000–8100) expose remote control functionality for mobile and desktop clients.
  * Token-based authentication using bearer tokens and static PINs.
* **Identified Vulnerabilities & Flaws:**
  1. **Trivial Token Authentication Bypass (`api/pc_control_api.py` lines 44–47):**
     ```python
     if token not in VALID_TOKENS:
         if len(token) < 10:
             raise HTTPException(status_code=401, detail="Invalid token")
     ```
     Any token string with a length of 10 or more characters is treated as valid! This allows any client on the local network to bypass authentication entirely.
  2. **Unauthenticated Arbitrary File Download & Directory Traversal:**
     * `GET /api/files?path=C:\`: Lists any directory across all drives without authentication (`verify_token` dependency is completely omitted).
     * `GET /api/file/download?path=...`: Returns arbitrary files (including `.env`, browser credentials, SSH keys) using unvalidated `FileResponse(path)`.
  3. **Command Injection in Mobile Control API (`mobile/server.py` line 248):**
     ```python
     os.system(f'start chrome --profile-directory="{req.extra}"')
     ```
     The `extra` parameter from the HTTP request is interpolated into `os.system` without sanitization, permitting command execution via shell injection.
  4. **Arbitrary File Upload Overwrite (`mobile/server.py` lines 354–356):**
     ```python
     file_path = os.path.join(upload_dir, file.filename)
     ```
     `file.filename` is not sanitized with `os.path.basename` or `secure_filename`. Supplying `../../core/security/security_manager.py` allows remote overwriting of core Python files.
  5. **Hardcoded Weak PINs:** Default PINs `0000` and `1234` are hardcoded in both backend services and configuration defaults.
  6. **CORS Misconfiguration:** `allow_origins=["*"]` allows any web application running in a local browser to issue cross-origin requests to the UGI API.

---

### 2.5 Automated Healing & Code Modification (`ugi_supervisor.py`)
* **Files Examined:** `ugi_supervisor.py` (lines 35–70)
* **Current Mechanisms:**
  * When a UGI process crash is detected, the supervisor extracts the faulty file path and crash traceback from `stderr`.
  * Sends the traceback and full source code to OpenAI `gpt-4o-mini` with a prompt asking for fixed code.
  * Directly writes the response back to `faulty_file` and restarts the process.
* **Identified Vulnerabilities & Flaws:**
  1. **Silent Production Code Overwrite:** The script opens `faulty_file` in write mode (`"w"`) and replaces the entire content with LLM output without human approval or review.
  2. **No Syntax or Compilation Validation:** The code is written directly without passing through `ast.parse` or `py_compile`. A hallucinated syntax error or invalid import will trigger an unrecoverable crash loop.
  3. **Prompt Injection / Backdoor Insertion:** If an exception occurs due to malicious external input (e.g., malformed network payload, crafted file name, hostile prompt), that input appears in the traceback. The LLM could be instructed via the traceback to inject backdoors, exfiltrate data, or disable security checks.
  4. **No Rollback or Snapshot:** No backup copy is preserved before overwriting. If the LLM produces destructive or partial code, original working code is permanently lost.

---

### 2.6 Plugin Architecture (`core/plugins/`)
* **Files Examined:** `core/plugins/plugin_manager.py`, `core/plugins/plugin_api.py`
* **Current Mechanisms:**
  * Folder-based plugin discovery scanning `plugins/` for `manifest.json` and `main.py`.
  * Dynamic import via `importlib.util.spec_from_file_location`.
* **Identified Vulnerabilities & Flaws:**
  1. **In-Process Unrestricted Execution:** Plugins run inside the main process without process sandboxing, restricted execution namespaces, or capability boundaries.
  2. **Self-Declared Permissions:** `validate_permissions(plugin_id, perm)` only verifies that `perm in manifest.get("permissions", [])`. A malicious or buggy plugin can grant itself full permissions simply by adding them to its manifest.
  3. **No Signature / Integrity Verification:** Plugin manifests and code files are not digitally signed or verified via SHA256 checksums, enabling unauthorized local file tampering.

---

### 2.7 Emergency Stop & Killswitch (`core/security/emergency_stop.py`)
* **Files Examined:** `core/security/emergency_stop.py`, `main.py`
* **Current Mechanisms:**
  * Binds global hotkey `Ctrl+Alt+Space` via Python `keyboard` library.
  * When triggered, logs a critical event to `db` and executes `os.kill(os.getpid(), signal.SIGTERM)`.
* **Identified Vulnerabilities & Flaws:**
  1. **Orphan Process Survival:** Terminating only the parent process (`os.getpid()`) leaves spawned subprocesses (PowerShell instances, CMD processes, Chrome automation, background workers) running detached on the host operating system.
  2. **No Cleanup or Rollback:** Does not abort active file writes, release held system locks, or revert in-flight operations.
  3. **No Network / API Emergency Stop:** No HTTP or WebSocket API exists for remote mobile clients or web dashboards to trigger emergency termination.

---

### 2.8 Secret Management & Data Protection (`config/settings.py`, `core/security/vault.py`)
* **Files Examined:** `config/settings.py`, `core/security/vault.py`
* **Current Mechanisms:**
  * Keys and secrets loaded from `.env` via `python-dotenv`.
  * `VaultManager` encrypts/decrypts files in `data/vault/` using Fernet.
* **Identified Vulnerabilities & Flaws:**
  1. **Plaintext File Storage:** API keys, database credentials, and secret keys reside in plaintext in the `.env` file within the application root directory.
  2. **Static Key Derivation Salt:** `Settings.derive_aes_key` uses a hardcoded static salt (`b'ugi_secure_salt_2026'`), reducing resistance to rainbow table and dictionary attacks.
  3. **JWT Secret Auto-Generation in Root:** If missing, `JWT_SECRET_KEY` is generated and written back to `.env` using `dotenv.set_key()`, requiring write permissions to the application directory.

---

## 3. Summary of Core Security Architecture Gaps

| Gap Category | Current State | Required Architecture Standard |
| :--- | :--- | :--- |
| **Permission Management** | Split between `SecurityManager` and `PermissionSystem`; no unified authority. | Single centralized `PermissionManager` with strict capability verification. |
| **Risk Classification** | Simple 4-word blacklist + string prefixes. | Dynamic AST & argument-aware `RiskClassifier` covering Low, Medium, High, and Critical. |
| **Approval Workflow** | Blocking Tkinter modal, no timeout, auto-rejects in headless mode. | Multi-channel `ApprovalManager` (Desktop GUI, Web/WS, CLI) with parameter binding and timeouts. |
| **Tool Sandboxing** | Direct in-process `func(**kwargs)` execution. | Isolated subprocess sandbox with Windows Job Objects, timeout, resource caps, and directory bounds. |
| **File Protection** | Unrestricted filesystem access across all drives (`C:\`, etc.). | Strict workspace root containment, path traversal sanitization, and protected directory deny-lists. |
| **Rollback & Recovery** | Non-existent; destructive changes are permanent. | Pre-execution snapshot manager with rollback journal and automatic undo on failure. |
| **Auto-Healer** | Direct file overwrite via LLM output without review or validation. | Sandboxed patch proposal with syntax validation, diff generation, and mandatory human confirmation. |
| **Emergency Stop** | `os.kill(os.getpid())` leaving orphan child processes. | Comprehensive process-tree termination, lock release, and remote trigger support. |
| **Audit Logging** | Unstructured debug logs mixed with basic SQLite events. | Structured, append-only, tamper-resistant security audit log with SHA256 integrity chaining. |

