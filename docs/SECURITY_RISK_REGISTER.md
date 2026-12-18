# UGI AI — Security Risk Register (Phase 2)

**Document Version:** 1.0.0  
**Status:** Approved for Remediation Planning  
**Risk Scoring System:** Qualitative Severity (CRITICAL, HIGH, MEDIUM, LOW) based on Common Weakness Enumeration (CWE) and CVSS v3.1 vector concepts.  

---

## 1. Risk Scoring & Severity Definitions

| Severity | Impact | Exploitability | Typical Remediation SLA |
| :--- | :--- | :--- | :--- |
| **CRITICAL** | Complete host system compromise, arbitrary remote code execution, unauthenticated data exfiltration. | Trivial or automated via local network / prompt input. | Immediate / Phase 2 Priority 1 |
| **HIGH** | Significant system modification, unauthorized file deletion/overwrite, security control bypass. | Moderate, requires network access or standard user privilege. | Phase 2 Priority 2 |
| **MEDIUM** | Denial of service, resource exhaustion, sensitive configuration exposure, partial privilege escalation. | Requires specific preconditions or local interaction. | Phase 2 Priority 3 |
| **LOW** | Minor information leakage, inconsistent error handling, architectural debt with limited exploitability. | Low probability, high complexity. | Next Release Cycle |

---

## 2. Vulnerability Register Matrix

| Risk ID | Title | Severity | CWE | Impacted Files & Lines | Description & Attack Vector | Recommended Remediation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **SEC-01** | Unauthenticated Arbitrary File Download & Directory Traversal | **CRITICAL** | CWE-22, CWE-306 | `api/pc_control_api.py`<br>`lines 85–114` | `/api/files` and `/api/file/download` have no authentication checks (`Depends(verify_token)` omitted). Any client on the local network can browse drive `C:\` and download `.env`, browser credentials, or registry hives. | Add mandatory authentication dependencies, enforce strict workspace root containment, and reject any path outside approved directories. |
| **SEC-02** | Silent Overwrite of Production Source Code by AutoHealer | **CRITICAL** | CWE-94, CWE-502 | `ugi_supervisor.py`<br>`lines 61–63` | When any process crashes, AutoHealer asks `gpt-4o-mini` for code fixes and overwrites Python files directly with `open(faulty_file, 'w')`. An attacker can manipulate errors or prompt injection to insert backdoors. No syntax check or rollback. | Require syntax validation (`ast.parse`), automated unit tests, human approval dialog with unified diff, and mandatory pre-modification backup snapshot. |
| **SEC-03** | Trivial Authentication Bypass in PC Control API | **CRITICAL** | CWE-287 | `api/pc_control_api.py`<br>`lines 44–47` | The token verification logic accepts any bearer token string whose length is $\ge 10$ characters without validating against `VALID_TOKENS`. Allows immediate remote takeover. | Replace with robust JWT validation using centralized `AuthManager`, cryptographically secure secret verification, and token revocation tables. |
| **SEC-04** | Remote Command Injection via Mobile Server API | **CRITICAL** | CWE-78 | `mobile/server.py`<br>`lines 248, 250, 267` | Parameters such as `req.extra` and command actions are interpolated directly into `os.system(...)` strings (e.g. `start chrome --profile-directory="{req.extra}"`). Shell metacharacters allow execution of arbitrary commands. | Eliminate all `os.system()` and `shell=True` calls. Use parameter lists in `subprocess.run(args, shell=False)` with strict argument whitelisting. |
| **SEC-05** | Arbitrary File Upload & Path Traversal | **HIGH** | CWE-22, CWE-434 | `mobile/server.py`<br>`lines 350–358` | File uploads directly join `upload_dir` with `file.filename` without stripping directory separators. Supplying `../../app/main.py` allows overwriting application binaries. | Use `os.path.basename` on upload file names, enforce approved storage folders, and validate file extensions/MIME types. |
| **SEC-06** | Inadequate Command Filtering & Hardcoded Admin Bypass | **HIGH** | CWE-184, CWE-269 | `core/security/security_manager.py`<br>`main.py line 77` | Command security uses naive string prefix matching (`cmd_lower.startswith(...)`), easily defeated by chaining or PowerShell cmdlets. In addition, `main.py` enables Admin Mode unconditionally on startup. | Implement an AST/token-based `RiskClassifier` covering cmdlets, binaries, and script engines. Disallow automatic admin mode; require explicit user elevation. |
| **SEC-07** | In-Process Un-Sandboxed Tool & Plugin Execution | **HIGH** | CWE-265, CWE-829 | `core/tool_manager/manager.py`<br>`core/plugins/plugin_manager.py` | Tools and plugins execute directly in the host Python process. A malicious plugin or hallucinated tool invocation has full OS, network, and memory privileges without timeouts. | Implement a dedicated `SandboxManager` utilizing subprocess isolation, execution timeouts, Windows Job Objects, and restricted process tokens. |
| **SEC-08** | Incomplete Emergency Stop Process Termination | **HIGH** | CWE-404 | `core/security/emergency_stop.py`<br>`lines 24–26` | `EmergencyStop` executes `os.kill(os.getpid(), signal.SIGTERM)`, which only kills the parent Python process. Spawned child processes (e.g., PowerShell, Node, CMD, browser) remain active. | Update emergency stop to enumerate and terminate the entire process tree using `psutil.Process().children(recursive=True)`, release locks, and notify remote clients. |
| **SEC-09** | Lack of Transaction Rollback for Destructive Operations | **MEDIUM** | CWE-223 | `automation/pc_control.py`<br>`core/tool_manager/manager.py` | File modifications, deletions, and configuration changes cannot be undone. When an AI tool causes unintended destruction, no transaction history or file snapshot exists. | Introduce a `RollbackManager` that creates timestamped shadow copies in a staging directory before file modifications and supports single-click recovery. |
| **SEC-10** | Unrestricted Telegram Pairing & Command Execution | **HIGH** | CWE-306, CWE-862 | `core/communication/telegram_controller.py`<br>`lines 82, 130` | If `self.chat_id` is empty, any Telegram user sending `/pair` is immediately authenticated without verifying `self.auth_pin`. The user can then issue `/run <cmd>` with `bypass_sandbox=True`. | Enforce strict PIN verification regardless of current pairing state; route `/run` commands through the central permission and risk engine. |
| **SEC-11** | Hardcoded Static Salt in Key Derivation | **MEDIUM** | CWE-326, CWE-916 | `config/settings.py`<br>`line 53` | AES key derivation uses a static hardcoded salt (`b'ugi_secure_salt_2026'`) across all installations. Weakens resistance to precomputed dictionary attacks. | Generate a unique random 16-byte salt per installation stored securely in the local keystore. |
| **SEC-12** | Excessive JWT Expiry Duration (1 Year) | **MEDIUM** | CWE-613 | `core/security/auth_manager.py`<br>`line 16` | JWT tokens issued for mobile/paired devices have a 1-year lifetime with no token revocation or blacklisting mechanism. | Reduce default JWT expiration to 7 days, implement refresh token rotation, and maintain an active token revocation table in SQLite. |
| **SEC-13** | Missing System Command Execution Handler | **MEDIUM** | CWE-390 | `automation/pc_control.py` | Multiple modules call `PCController.execute_system_command(...)`, which does not exist, causing unhandled runtime crashes during execution. | Implement a secure `execute_system_command` inside `automation/pc_control.py` that delegates directly to `SandboxManager` with full validation. |
| **SEC-14** | Permissive CORS Configuration (`allow_origins=["*"]`) | **MEDIUM** | CWE-942 | `mobile/server.py`<br>`lines 36–42` | Global CORS wildcard allows any webpage running in the user's browser to send requests to local UGI API ports on `localhost`. | Restrict CORS origins to explicit localhost origins (`http://localhost:3000`, `http://127.0.0.1:8080`, etc.) and approved mobile client schemes. |

---

## 3. Risk Prioritization Matrix

```
  High Impact  │   SEC-06, SEC-07, SEC-08, SEC-10   │   SEC-01, SEC-02, SEC-03, SEC-04
               │   (High Priority)                   │   (CRITICAL - Fix First)
               ├─────────────────────────────────────┼───────────────────────────────────
  Low Impact   │   SEC-11, SEC-12, SEC-14            │   SEC-05, SEC-09, SEC-13
               │   (Low Priority)                    │   (Medium Priority)
               └─────────────────────────────────────┴───────────────────────────────────
                                 Low Likelihood                       High Likelihood
```

---

## 4. Remediation Sign-Off Requirements

Prior to entering implementation:
1. Architectural review of unified `PermissionManager` and `RiskClassifier`.
2. Approval of GUI and remote approval workflows.
3. Review of file protection boundaries to ensure non-interference with normal application workspace operations.

