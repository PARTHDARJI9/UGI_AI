"""
PENTHER / UGI Remote Tunnel Manager
Provides secure HTTPS/WSS tunnel access over 4G/5G outside local Wi-Fi
using Cloudflare Quick Tunnel (cloudflared), Tailscale, or UGI_CLOUD_URL.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.request
from pathlib import Path
from typing import Optional

CLOUDFLARED_URL_RE = re.compile(r"https://[a-zA-Z0-9\-]+\.trycloudflare\.com")
CLOUDFLARED_DOWNLOAD_URL = (
    "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"
)


class RemoteTunnelManager:
    """Manages an external HTTPS/WSS tunnel pointing to the local PENTHER server."""

    def __init__(self, port: int = 8083):
        self.port = port
        self.state_dir = Path.home() / ".penther_pc"
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.state_dir / "tunnel_state.json"
        self.tools_dir = Path(__file__).resolve().parents[2] / "tools"
        self._proc: Optional[subprocess.Popen] = None
        self._public_url: Optional[str] = (os.getenv("UGI_CLOUD_URL") or "").strip() or None
        self._provider: str = "env" if self._public_url else "none"
        self._last_error: Optional[str] = None
        self._lock = threading.Lock()

    def find_cloudflared(self) -> Optional[str]:
        """Locate cloudflared binary in PATH, local tools/, or standard Windows locations."""
        candidates = [
            shutil.which("cloudflared"),
            str(self.tools_dir / "cloudflared.exe"),
            r"C:\Program Files\cloudflared\cloudflared.exe",
            r"C:\Program Files (x86)\cloudflared\cloudflared.exe",
            str(Path.home() / "AppData" / "Local" / "cloudflared" / "cloudflared.exe"),
        ]
        for path in candidates:
            if path and Path(path).is_file():
                return str(path)
        return None

    def find_tailscale(self) -> Optional[str]:
        return shutil.which("tailscale") or (
            r"C:\Program Files\Tailscale\tailscale.exe"
            if Path(r"C:\Program Files\Tailscale\tailscale.exe").is_file()
            else None
        )

    def ensure_cloudflared(self) -> Optional[str]:
        """Return existing cloudflared path or download official Windows binary into tools/."""
        existing = self.find_cloudflared()
        if existing:
            return existing
        self.tools_dir.mkdir(parents=True, exist_ok=True)
        dest = self.tools_dir / "cloudflared.exe"
        try:
            urllib.request.urlretrieve(CLOUDFLARED_DOWNLOAD_URL, str(dest))
            if dest.is_file() and dest.stat().st_size > 1_000_000:
                return str(dest)
        except Exception as exc:
            self._last_error = f"cloudflared download failed: {exc}"
        return None

    def start_tunnel(self, port: Optional[int] = None, auto_download: bool = False, timeout: float = 15.0) -> dict:
        """Start a Cloudflare Quick Tunnel to http://127.0.0.1:<port>."""
        with self._lock:
            target_port = port or self.port
            if self._proc and self._proc.poll() is None and self._public_url:
                return self.get_status()

            exe = self.ensure_cloudflared() if auto_download else self.find_cloudflared()
            if not exe:
                self._last_error = (
                    "cloudflared.exe not found. Run ensure_cloudflared() or install Cloudflare.cloudflared."
                )
                return self.get_status()

            self._last_error = None
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            self._proc = subprocess.Popen(
                [exe, "tunnel", "--url", f"http://127.0.0.1:{target_port}", "--no-autoupdate"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creationflags,
            )
            self._provider = "cloudflared"

        url_found = self._wait_for_url(timeout=timeout)
        if url_found:
            self._public_url = url_found
            self._save_state()
        return self.get_status()

    def _wait_for_url(self, timeout: float = 15.0) -> Optional[str]:
        deadline = time.time() + timeout
        proc = self._proc
        if not proc or not proc.stdout:
            return None

        def _reader():
            try:
                for line in proc.stdout:
                    m = CLOUDFLARED_URL_RE.search(line)
                    if m:
                        self._public_url = m.group(0)
                        self._save_state()
                        break
            except Exception:
                pass

        t = threading.Thread(target=_reader, daemon=True)
        t.start()
        while time.time() < deadline:
            if self._public_url and "trycloudflare.com" in self._public_url:
                return self._public_url
            if proc.poll() is not None:
                self._last_error = f"cloudflared exited with code {proc.returncode}"
                break
            time.sleep(0.25)
        return self._public_url

    def stop_tunnel(self) -> dict:
        with self._lock:
            if self._proc and self._proc.poll() is None:
                self._proc.terminate()
                try:
                    self._proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self._proc.kill()
            self._proc = None
            if self._provider == "cloudflared":
                self._public_url = (os.getenv("UGI_CLOUD_URL") or "").strip() or None
                self._provider = "env" if self._public_url else "none"
            self._save_state()
            return self.get_status()

    def _save_state(self):
        payload = {
            "active": bool(self._proc and self._proc.poll() is None) or bool(self._public_url),
            "provider": self._provider,
            "public_url": self._public_url,
            "ios_url": f"{self._public_url}/ios" if self._public_url else None,
            "port": self.port,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        try:
            self.state_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception:
            pass

    def get_status(self) -> dict:
        running = bool(self._proc and self._proc.poll() is None)
        return {
            "active": running or bool(self._public_url),
            "process_running": running,
            "provider": self._provider,
            "public_url": self._public_url,
            "ios_url": f"{self._public_url}/ios" if self._public_url else None,
            "cloudflared_available": bool(self.find_cloudflared()),
            "tailscale_available": bool(self.find_tailscale()),
            "last_error": self._last_error,
            "port": self.port,
        }


_tunnel_singleton: Optional[RemoteTunnelManager] = None


def get_tunnel_manager(port: int = 8083) -> RemoteTunnelManager:
    global _tunnel_singleton
    if _tunnel_singleton is None:
        _tunnel_singleton = RemoteTunnelManager(port=port)
    return _tunnel_singleton
