import os
import sys
import time
import psutil

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).lower()
TARGET_SCRIPTS = (
    "ugi_supervisor.py",
    "launch_ugi.py",
    "ugi_hotkey_listener.py",
)


def _matches_target(cmdline: list[str], targets: tuple[str, ...]) -> bool:
    if not cmdline:
        return False
    joined = " ".join(cmdline).lower()
    if "stop_ugi.py" in joined:
        return False
    if any(t in joined for t in targets):
        # Also verify it belongs to this workspace (or relative script invocation)
        return (PROJECT_ROOT in joined) or ("python" in cmdline[0].lower())
    return False


def _terminate_matching(targets: tuple[str, ...]) -> int:
    current_pid = os.getpid()
    parent_pid = os.getppid()
    matched = []

    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            pid = proc.info["pid"]
            if pid in (current_pid, parent_pid):
                continue
            if _matches_target(proc.info.get("cmdline") or [], targets):
                matched.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    for proc in matched:
        try:
            proc.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    _, alive = psutil.wait_procs(matched, timeout=3)
    for proc in alive:
        try:
            proc.kill()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    return len(matched)


def main() -> int:
    # 1. Stop supervisor watchdog first so it cannot respawn launch_ugi.py
    stopped_supervisor = _terminate_matching(("ugi_supervisor.py",))
    if stopped_supervisor:
        time.sleep(0.3)

    # 2. Stop UGI main processes
    stopped_apps = _terminate_matching(TARGET_SCRIPTS)
    total = stopped_supervisor + stopped_apps

    if total > 0:
        print(f"UGI AI closed successfully (stopped {total} process(es)).")
    else:
        print("UGI AI is not currently running.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
