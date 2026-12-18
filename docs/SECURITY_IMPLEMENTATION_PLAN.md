# UGI AI — Phase 2: Security Architecture Implementation Plan

**Document Version:** 1.0.0  
**Status:** Pending User Review  
**Target Milestone:** Phase 2 Complete Security Hardening  
**Target Platform:** Windows 10 / Windows 11  

---

## 1. Architectural Strategy & Guiding Principles

1. **Non-Destructive Refactoring:** All existing working capabilities (voice assistants in Gujarati/Hindi/English, PC control, tools, mobile API, plugins, supervisor) will remain fully operational. Security controls will wrap and guard execution paths without deleting legitimate features.
2. **Centralized Authority:** Unify fragmented security mechanisms into a single, authoritative `core/security/` package. The tool manager, agents, plugins, supervisor, and remote APIs must all query this single source of truth.
3. **Defense-in-Depth:** Multiple complementary layers:
   * **Authentication & Authorization:** Verify identity and tokens.
   * **Risk Classification:** Dynamically inspect targets, operations, and arguments.
   * **Human Approval Workflow:** Prompt the user for High/Critical actions with complete context and expiration.
   * **Process & File Sandboxing:** Isolate execution, apply timeouts, restrict directories, and terminate cleanly.
   * **Transaction Rollback:** Snapshot files prior to write/delete operations for instant recovery.
   * **Tamper-Resistant Auditing:** Log every decision and event with hash integrity.
   * **Process-Tree Emergency Stop:** Immediately kill the entire tree of parent and child processes.

---

## 2. Target Security Architecture

```mermaid
flowchart TD
    subgraph Request_Sources["Request Sources"]
        Agent["AI Agents (Executor, Planner)"]
        Plugin["UGI Plugins"]
        Mobile["Mobile API / Web Dashboard"]
        Telegram["Remote Telegram Controller"]
        Supervisor["AutoHealer / Supervisor"]
    end

    subgraph Security_Gate["Unified Security Gateway"]
        Auth["Authentication & Token Verification"]
        Risk["Risk Classification Engine (RiskClassifier)"]
        Perm["Centralized Permission Manager"]
        Approval["User Approval Center (GUI / WS / Prompt)"]
    end

    subgraph Defense_Execution["Guarded Execution Layer"]
        Sandbox["Sandboxed Subprocess Runner (SandboxManager)"]
        FileProt["File Protection Service (FileProtectionService)"]
        Rollback["Rollback & Snapshot Manager (RollbackManager)"]
        Killswitch["Process-Tree Emergency Stop (EmergencyStop)"]
    end

    subgraph Storage_Audit["Audit & Recovery Store"]
        AuditLog["Audit Logger (HMAC-chained logs)"]
        BackupStore["Snapshot Backup Directory (data/backups)"]
        DB["SQLite Security Event Journal"]
    end

    Request_Sources --> Auth
    Auth --> Perm
    Perm --> Risk
    Risk -->|Low Risk: Auto-allow| Sandbox
    Risk -->|Medium Risk: Policy Check| Sandbox
    Risk -->|High/Critical Risk| Approval
    Approval -->|User Approved| Sandbox
    Approval -->|User Denied| AuditLog

    Sandbox --> FileProt
    FileProt --> Rollback
    Rollback --> BackupStore
    Sandbox --> AuditLog
    Killswitch -.->|Global Hotkey / Remote API| Sandbox
    Killswitch --> AuditLog
```

---

## 3. Core Modules & Implementation Specifications

### Step 2.1: Centralized Permission Manager (`core/security/permission_manager.py`)
* **Purpose:** Single authority for evaluating whether any actor (Agent, Plugin, Remote API, Supervisor) can perform an operation.
* **Risk Categories:**
  * `LOW`: Read system telemetry, inspect safe workspace files, compute basic answers, display info.
  * `MEDIUM`: Create or edit approved files in workspace, browser navigation, read non-sensitive logs.
  * `HIGH`: File deletion, executing PowerShell/CMD commands, network requests, sending messages, changing settings.
  * `CRITICAL`: Administrator privilege escalation, registry modification, executing untrusted scripts, bulk deletions, killing external processes.
* **Key Class Design:**
  ```python
  class PermissionManager:
      def request_permission(self, actor: str, action: str, target: str, params: dict) -> Tuple[bool, str, RiskLevel]:
          """Evaluates permission, determines risk, triggers approval if required, and returns decision."""
      def grant_temporary_session(self, action: str, target: str, duration_seconds: int = 300):
          """Grants short-lived permission for eligible Medium-risk repetitive actions."""
      def revoke_session(self, token: str):
          """Immediately invalidates any granted session."""
  ```

---

### Step 2.2: Dynamic Risk Classifier (`core/security/risk_classifier.py`)
* **Purpose:** Analyzes commands, file paths, and tool parameters to determine exact risk levels without relying on naive prefix matching.
* **Inspection Logic:**
  * **Shell Command Analysis:** Tokenizes input; detects chained operators (`&&`, `||`, `;`), PowerShell cmdlets (`Remove-Item`, `Invoke-Expression`, `Start-Process`), encoded commands (`-EncodedCommand`), registry modifiers (`reg add`, `Set-ItemProperty`).
  * **Path & File Analysis:** Checks path resolution against sensitive system locations (`C:\Windows`, `System32`, `Program Files`, user roots, `.git`, `.env`).
  * **Tool Risk Lookup:** Maps registered tools to baseline risks with dynamic argument elevation.

---

### Step 2.3: Multi-Channel User Approval Center (`core/security/approval_manager.py`)
* **Purpose:** Displays clear, non-bypassable approval dialogs to the user with exact details, consequence assessment, timeout, and rollback availability.
* **Channels Supported:**
  1. **Desktop GUI Dialog (PySide6 / Tkinter):** Non-blocking modal with countdown timer (default 30 seconds).
  2. **WebSocket / Remote Bridge:** Sends approval requests to the Web Admin Panel and Mobile App with instant push and biometric confirmation.
  3. **Console / Headless Fallback:** Interactive CLI prompt when running in developer terminal.
* **Dialog Information Display:**
  * Action Name & Category.
  * Requesting Agent / Plugin name.
  * Exact operation & argument payload.
  * Target path, URL, or process.
  * Risk Level (Visual color coding: Amber for High, Crimson for Critical).
  * Expected consequences & whether automatic rollback is supported.
  * Actions: `[Approve Once]`, `[Deny]`, `[Cancel]`, `[Approve for This Session]` (only for Low/Medium).
* **Guarantees:**
  * Auto-rejects upon timeout (default: Deny on expiration).
  * Tied to parameter hash: if arguments mutate between approval and execution, approval is invalidated.
  * AI-generated text is strictly forbidden from simulating user confirmation.

---

### Step 2.4: Sandboxed Tool Execution System (`core/security/sandbox_manager.py`)
* **Purpose:** Runs tools, scripts, and shell commands in isolated worker processes with strict resource limits, execution timeouts, and path boundaries.
* **Windows-Specific Hardening:**
  * **No raw `shell=True`:** Uses structured command argument arrays with sanitized executable paths.
  * **Subprocess Isolation:** Commands run in isolated child processes with captured `stdout`, `stderr`, and exit code.
  * **Process Tracking:** Tracks all child PID allocations in an active process registry for immediate group cleanup.
  * **Execution Timeouts:** Defaults to 30-second execution caps (configurable per tool) to prevent runaway loops.
  * **Windows Job Objects:** Where available, assigns subprocesses to restricted Job Objects with memory caps (e.g., 512MB) and kill-on-job-close semantics.

---

### Step 2.5: File Protection Service (`core/security/file_protection.py`)
* **Purpose:** Protects the local filesystem from path traversal, unauthorized directory browsing, and destructive operations.
* **Rules & Policies:**
  1. **Approved Workspace Root:** Resolves absolute canonical paths (`os.path.realpath`) and verifies containment within approved project folders and user workspace directories.
  2. **Path Traversal Prevention:** Blocks any attempt to utilize `..`, relative navigation outside approved roots, or alternate data streams.
  3. **System Folder Deny-List:** Strictly blocks writes, deletions, and execution inside:
     * `C:\Windows\`, `C:\Windows\System32\`
     * `C:\Program Files`, `C:\Program Files (x86)`
     * User profile sensitive directories (`AppData\Local\Google\Chrome`, SSH keys `~/.ssh/`)
     * Project security files (`.env`, `ugi_memory.db`, `core/security/`)
  4. **Read Protection:** Unauthenticated remote clients cannot read or download files outside the designated `downloads/` or `assets/` directories.

---

### Step 2.6: Rollback & Recovery Architecture (`core/security/rollback_manager.py`)
* **Purpose:** Ensures destructive operations (file edits, deletions, batch operations) can be reversed safely.
* **Mechanism:**
  * **Pre-Execution Snapshot:** Before executing an approved file edit or delete, `RollbackManager` creates a timestamped copy in `data/backups/transactions/{transaction_id}/`.
  * **Transaction Journal:** Records original path, backup path, SHA256 checksum, actor, and status in SQLite.
  * **Rollback API:** Supports `rollback_transaction(transaction_id)` to restore modified or deleted files with one click.
  * **Pruning:** Automatically clears transaction backups older than 7 days or exceeding 500MB total storage.

---

### Step 2.7: Secure AI Auto-Healer (`ugi_supervisor.py`)
* **Purpose:** Hardens the self-healing watchdog to prevent silent source-code corruption or backdoor injection.
* **Safeguards:**
  1. **Pre-modification Backup:** Takes a snapshot of `faulty_file` into `data/backups/autohealer/` before any edits.
  2. **AST Syntax & Compilation Check:** Runs `ast.parse()` and `py_compile.compile()` on the LLM output in memory. If syntax errors exist, rejects the patch immediately.
  3. **Unified Diff Generation:** Calculates a readable `unified_diff` between the original and patched code.
  4. **Mandatory Human Approval:** In desktop/interactive mode, displays the proposed diff in the Approval Dialog. No production file is modified without explicit user approval.
  5. **Rollback on Crash:** If a patched file causes a secondary crash upon restart, automatically restores the original pre-patch backup.

---

### Step 2.8: Secure Plugin Execution Architecture (`core/plugins/`)
* **Purpose:** Enforces capability boundaries on third-party and local plugins.
* **Safeguards:**
  1. **Capability Enforcement:** Plugins must declare requested capabilities (`filesystem:read`, `network:http`, `pc:control`). The `PermissionManager` grants only user-approved capabilities.
  2. **Manifest Schema Validation:** Validates `manifest.json` against a strict JSON schema (requiring `name`, `version`, `author`, `permissions`, `entry_point`).
  3. **Checksum Verification:** Calculates SHA256 hashes of plugin files upon registration to detect external tampering.

---

### Step 2.9: Structured Tamper-Resistant Audit Logger (`core/security/audit_logger.py`)
* **Purpose:** Centralized recording of all security-relevant operations.
* **Fields Captured:**
  * Timestamp (ISO 8601 UTC).
  * Actor (Agent Name, Plugin ID, User PIN, Remote API Client).
  * Action & Target (File path, URL, process name, command).
  * Risk Level (LOW, MEDIUM, HIGH, CRITICAL).
  * Approval Status (AUTO_ALLOWED, USER_APPROVED, USER_DENIED, EXPIRED).
  * Execution Outcome (SUCCESS, FAILED, TIMEOUT, TERMINATED).
  * HMAC-SHA256 Chaining: Each log entry hashes previous entry's checksum, preventing log alteration or deletion.

---

### Step 2.10: Process-Tree Emergency Stop (`core/security/emergency_stop.py`)
* **Purpose:** Immediately and completely terminates all running tasks and processes across the entire process hierarchy.
* **Enhancements:**
  1. **Process-Tree Traversal:** Uses `psutil.Process(os.getpid()).children(recursive=True)` to enumerate and terminate all spawned PowerShell, CMD, browser, and worker child processes with `SIGKILL`.
  2. **Thread & Task Cancellation:** Cancels all active `asyncio` background tasks and thread pool workers.
  3. **Lock & File Release:** Closes open database connections and releases file locks.
  4. **Multi-Interface Trigger:** Can be activated via:
     * Global Hotkey: `Ctrl+Alt+Space`
     * REST Endpoint: `POST /api/emergency_stop` (protected with PIN/Token)
     * Desktop UI Emergency Kill Button

---

### Step 2.11: API & Remote Controller Hardening (`api/`, `mobile/`)
* **Fixes Applied:**
  1. **`api/pc_control_api.py`:**
     * Remove arbitrary length token bypass (`len(token) >= 10`).
     * Integrate with `AuthManager` JWT verification.
     * Guard `/api/files` and `/api/file/download` with authentication and `FileProtectionService`.
     * Implement secure `execute_system_command` delegating to `SandboxManager`.
  2. **`mobile/server.py`:**
     * Sanitize upload file names using `os.path.basename` and limit to `downloads/`.
     * Replace `os.system(...)` with sanitized, non-shell execution paths.
     * Restrict CORS to explicit allowed localhost origins.
  3. **`core/communication/telegram_controller.py`:**
     * Enforce strict PIN verification even when un-paired.
     * Route `/run` commands through `PermissionManager` and `SandboxManager`.

---

## 4. Security Testing Suite (`tests/security/`)

We will create a comprehensive, automated security testing suite in `tests/security/` covering:
1. `test_permission_manager.py`: Validates risk classification and policy enforcement across Low, Medium, High, and Critical actions.
2. `test_sandbox_manager.py`: Verifies process isolation, argument sanitization, execution timeouts, and cancellation.
3. `test_file_protection.py`: Verifies path traversal rejection, workspace root containment, and protected system folder blocking.
4. `test_approval_workflow.py`: Validates timeout behavior, parameter binding, and rejection on tampering.
5. `test_autohealer_security.py`: Validates that invalid syntax, prompt injection, and unapproved patches are blocked from modifying files.
6. `test_api_vulnerabilities.py`: Tests against token bypass, unauthenticated file downloads, and shell injection.
7. `test_emergency_stop.py`: Verifies that child processes are reliably killed and system state is cleaned up.

---

## 5. Implementation Roadmap & Phased Execution Steps

| Phase / Step | Actions & Deliverables | Verification Milestone |
| :--- | :--- | :--- |
| **Phase 2.1 (Current)** | **Audit & Planning:** Deliver `SECURITY_AUDIT.md`, `SECURITY_RISK_REGISTER.md`, `SECURITY_IMPLEMENTATION_PLAN.md`. Present findings for user review. | User review and plan approval. |
| **Phase 2.2** | **Central Security Core:** Implement `PermissionManager`, `RiskClassifier`, `AuditLogger`, `FileProtectionService`, `RollbackManager`. | Unit tests passing for core logic. |
| **Phase 2.3** | **Sandbox & Approval:** Implement `SandboxManager`, `ApprovalManager`, enhanced `EmergencyStop`. | Subprocess isolation & timeout tests passing. |
| **Phase 2.4** | **API & Automation Hardening:** Fix `api/pc_control_api.py`, `mobile/server.py`, `telegram_controller.py`, `automation/pc_control.py`. | No token bypass, traversal, or injection. |
| **Phase 2.5** | **Supervisors & Plugins:** Harden `ugi_supervisor.py` (AST checks, diff, approval) and `PluginManager` capability validation. | Safe self-healing test passes. |
| **Phase 2.6** | **Security Test Suite & Verification:** Run full test suite in `tests/security/` and run `verify_system.py` to guarantee zero regressions. | All security tests green; 100% feature compatibility. |

