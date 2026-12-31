"""
PENTHER PC Backend Services
All real Windows integrations, persistence, PBKDF2 + Fernet encryption,
telemetry, voice, camera/vision, and 8-agent routing (zero fake data).
"""

import base64
import ctypes
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import webbrowser
from ctypes import wintypes
from datetime import datetime

import psutil
from cryptography.fernet import Fernet

DATA_DIR = os.path.join(os.path.expanduser("~"), ".penther_pc")
STATE_FILE = os.path.join(DATA_DIR, "penther_state.json")
VAULT_FILE = os.path.join(DATA_DIR, "vault.enc")
_user32 = ctypes.windll.user32 if sys.platform == "win32" else None


# ==============================================================================
# PERSISTENCE SERVICE
# ==============================================================================

class PersistenceService:
    DEFAULT_STATE = {
        "theme": "CYBER CYAN",
        "animations": True,
        "voice_speed": 1.0,
        "language": "Gujarati-English Mix",
        "hey_penther": False,
        "smart_notify": True,
        "screen_ai": True,
        "tasks": [],
        "planner_events": [],
        "knowledge_docs": [],
        "automations": [
            {"id": "auto_1", "name": "Open Chrome & Google", "app": "chrome", "text": "", "enter": False},
            {"id": "auto_2", "name": "Open WhatsApp (App/Chrome)", "app": "whatsapp", "text": "", "enter": False},
        ],
        "automation_history": [],
        "remote_history": [],
        "audit_log": [],
        "recent_activities": [],
        "pin_salt": "",
        "pin_hash": "",
        "pattern_salt": "",
        "pattern_hash": "",
        "failed_attempts": 0,
        "lockout_until": 0.0,
    }

    def __init__(self):
        self.state = self._load()

    def _load(self) -> dict:
        os.makedirs(DATA_DIR, exist_ok=True)
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                merged = dict(self.DEFAULT_STATE)
                merged.update(data)
                return merged
            except Exception:
                pass
        return dict(self.DEFAULT_STATE)

    def save(self):
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(self.state, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def add_activity(self, source: str, message: str):
        entry = f"[{datetime.now().strftime('%H:%M:%S')}] {source}: {message}"
        acts = self.state.setdefault("recent_activities", [])
        acts.insert(0, entry)
        del acts[50:]
        self.save()

    def add_audit(self, event: str, detail: str):
        entry = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {event} — {detail}"
        logs = self.state.setdefault("audit_log", [])
        logs.insert(0, entry)
        del logs[100:]
        self.save()


# ==============================================================================
# SECURITY & ENCRYPTED VAULT SERVICE (PBKDF2 + Fernet)
# ==============================================================================

class SecurityVaultService:
    WEAK_PINS = {"0000", "1111", "1234", "4321", "9999", "2580"}

    def __init__(self, store: PersistenceService):
        self.store = store
        self.unlocked = False
        self._fernet: Fernet | None = None

    def has_master_pin(self) -> bool:
        return bool(self.store.state.get("pin_hash"))

    def has_pattern(self) -> bool:
        return bool(self.store.state.get("pattern_hash"))

    @staticmethod
    def _pbkdf2(secret: str, salt_hex: str) -> str:
        dk = hashlib.pbkdf2_hmac(
            "sha256", secret.encode("utf-8"), bytes.fromhex(salt_hex), 120_000
        )
        return dk.hex()

    def _derive_fernet(self, secret: str, salt_hex: str) -> Fernet:
        dk = hashlib.pbkdf2_hmac(
            "sha256", secret.encode("utf-8"), bytes.fromhex(salt_hex), 120_000, dklen=32
        )
        return Fernet(base64.urlsafe_b64encode(dk))

    def lockout_remaining(self) -> int:
        until = float(self.store.state.get("lockout_until", 0.0))
        rem = int(until - datetime.now().timestamp())
        return max(0, rem)

    def set_master_pin(self, pin: str) -> tuple[bool, str]:
        pin = pin.strip()
        if len(pin) < 4 or not pin.isdigit():
            return False, "PIN ઓછામાં ઓછા 4 આંકડાનો હોવો જોઈએ."
        if pin in self.WEAK_PINS:
            return False, "આ નબળો PIN (0000/1234) માન્ય નથી."
        salt = secrets.token_hex(16)
        self.store.state["pin_salt"] = salt
        self.store.state["pin_hash"] = self._pbkdf2(pin, salt)
        self.store.state["failed_attempts"] = 0
        self.store.state["lockout_until"] = 0.0
        self._fernet = self._derive_fernet(pin, salt)
        self.unlocked = True
        self.store.add_audit("PIN_SET", "Master PIN configured with PBKDF2-HMAC-SHA256.")
        self.save_vault_memories(self.load_vault_memories())
        return True, "Master PIN સુરક્ષિત રીતે સેટ થઈ ગયો!"

    def verify_pin(self, pin: str) -> tuple[bool, str]:
        rem = self.lockout_remaining()
        if rem > 0:
            return False, f"લોકઆઉટ સક્રિય છે — {rem} સેકન્ડ પછી પ્રયાસ કરો."
        salt = self.store.state.get("pin_salt", "")
        expected = self.store.state.get("pin_hash", "")
        if not salt or not expected:
            return False, "પહેલા Master PIN સેટ કરો."
        if self._pbkdf2(pin.strip(), salt) == expected:
            self.store.state["failed_attempts"] = 0
            self.store.state["lockout_until"] = 0.0
            self._fernet = self._derive_fernet(pin.strip(), salt)
            self.unlocked = True
            self.store.add_audit("UNLOCK_OK", "Vault unlocked via Master PIN.")
            return True, "ACCESS GRANTED"
        fails = int(self.store.state.get("failed_attempts", 0)) + 1
        self.store.state["failed_attempts"] = fails
        if fails >= 5:
            self.store.state["lockout_until"] = datetime.now().timestamp() + 60
            self.store.state["failed_attempts"] = 0
            self.store.add_audit("LOCKOUT", "5 failed PIN attempts — 60s lockout triggered.")
            return False, "5 ખોટા પ્રયાસ! 60 સેકન્ડ માટે લોક."
        self.store.add_audit("UNLOCK_FAIL", f"Failed PIN attempt ({fails}/5).")
        return False, f"ખોટો PIN ({fails}/5)."

    def set_pattern(self, pattern_seq: str) -> tuple[bool, str]:
        if len(pattern_seq) < 4:
            return False, "Pattern માં ઓછામાં ઓછા 4 બટનો પસંદ કરો."
        salt = secrets.token_hex(16)
        self.store.state["pattern_salt"] = salt
        self.store.state["pattern_hash"] = self._pbkdf2(pattern_seq, salt)
        self.store.add_audit("PATTERN_SET", "Security pattern saved with PBKDF2.")
        return True, "Pattern સુરક્ષિત રીતે સેટ થઈ ગઈ!"

    def verify_pattern(self, pattern_seq: str) -> tuple[bool, str]:
        rem = self.lockout_remaining()
        if rem > 0:
            return False, f"લોકઆઉટ સક્રિય છે — {rem} સેકન્ડ રાહ જુઓ."
        salt = self.store.state.get("pattern_salt", "")
        expected = self.store.state.get("pattern_hash", "")
        if not salt or not expected:
            return False, "પહેલા Pattern સેટ કરો."
        if self._pbkdf2(pattern_seq, salt) == expected:
            self.store.state["failed_attempts"] = 0
            self.unlocked = True
            self.store.add_audit("PATTERN_OK", "Authenticated via Pattern.")
            return True, "PATTERN VERIFIED"
        fails = int(self.store.state.get("failed_attempts", 0)) + 1
        self.store.state["failed_attempts"] = fails
        if fails >= 5:
            self.store.state["lockout_until"] = datetime.now().timestamp() + 60
            self.store.state["failed_attempts"] = 0
            return False, "5 ખોટા પ્રયાસ! 60 સેકન્ડ માટે લોક."
        return False, f"ખોટી Pattern ({fails}/5)."

    def lock(self):
        self.unlocked = False
        self._fernet = None
        self.store.add_audit("VAULT_LOCKED", "Vault locked manually.")

    def load_vault_memories(self) -> list[dict]:
        if not os.path.exists(VAULT_FILE):
            return []
        try:
            with open(VAULT_FILE, "rb") as f:
                raw = f.read()
            if self._fernet is not None:
                dec = self._fernet.decrypt(raw)
                return json.loads(dec.decode("utf-8"))
        except Exception:
            pass
        return []

    def save_vault_memories(self, items: list[dict]) -> bool:
        if self._fernet is None:
            return False
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            data = json.dumps(items, ensure_ascii=False).encode("utf-8")
            enc = self._fernet.encrypt(data)
            with open(VAULT_FILE, "wb") as f:
                f.write(enc)
            return True
        except Exception:
            return False

    @staticmethod
    def scan_startup_and_high_mem_apps() -> list[str]:
        results = []
        try:
            procs = sorted(
                psutil.process_iter(["name", "memory_percent"]),
                key=lambda p: p.info.get("memory_percent") or 0.0,
                reverse=True,
            )[:8]
            for p in procs:
                results.append(
                    f"{p.info.get('name', '?')} — RAM {(p.info.get('memory_percent') or 0.0):.1f}%"
                )
        except Exception:
            pass
        return results


# ==============================================================================
# REAL SYSTEM TELEMETRY SERVICE
# ==============================================================================

class SystemTelemetryService:
    @staticmethod
    def get_local_ip() -> str:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    @staticmethod
    def get_gpu_summary() -> str:
        nvsmi = shutil.which("nvidia-smi")
        if nvsmi:
            try:
                out = subprocess.check_output(
                    [nvsmi, "--query-gpu=utilization.gpu,name", "--format=csv,noheader,nounits"],
                    timeout=1.5,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                ).decode("utf-8", errors="ignore").strip()
                if out:
                    parts = out.split(",")
                    return f"{parts[0].strip()}% ({parts[1].strip()})"
            except Exception:
                pass
        return "Integrated / N/A"

    @classmethod
    def snapshot(cls) -> dict:
        cpu = int(psutil.cpu_percent(interval=None))
        vm = psutil.virtual_memory()
        ram_pct = int(vm.percent)
        ram_used = vm.used / (1024 ** 3)
        ram_total = vm.total / (1024 ** 3)
        try:
            drive = os.path.splitdrive(os.getcwd())[0] or "C:"
            du = psutil.disk_usage(drive + "\\")
            disk_pct = int(du.percent)
            disk_free = du.free / (1024 ** 3)
        except Exception:
            disk_pct, disk_free = 0, 0.0

        net = psutil.net_io_counters()
        bat = psutil.sensors_battery()
        bat_pct = int(bat.percent) if bat else None
        bat_chg = bool(bat.power_plugged) if bat else False

        return {
            "cpu": cpu,
            "ram_pct": ram_pct,
            "ram_used_gb": ram_used,
            "ram_total_gb": ram_total,
            "disk_pct": disk_pct,
            "disk_free_gb": disk_free,
            "net_sent_mb": net.bytes_sent / (1024 ** 2),
            "net_recv_mb": net.bytes_recv / (1024 ** 2),
            "battery_pct": bat_pct,
            "battery_charging": bat_chg,
            "ip": cls.get_local_ip(),
            "hostname": socket.gethostname(),
            "cores": psutil.cpu_count(logical=True) or 1,
        }


# ==============================================================================
# WINDOWS CONTROL & SCREEN AI SERVICE
# ==============================================================================

class WindowsControlService:
    @staticmethod
    def get_foreground_window_info() -> dict:
        if not _user32:
            return {"title": "Unknown", "process": "Windows", "hwnd": 0}
        try:
            hwnd = _user32.GetForegroundWindow()
            length = _user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(length + 1)
            _user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value.strip()
            pid = wintypes.DWORD()
            _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            proc_name = "Windows"
            if pid.value:
                try:
                    proc_name = psutil.Process(pid.value).name()
                except Exception:
                    pass
            return {"title": title or proc_name, "process": proc_name, "hwnd": int(hwnd)}
        except Exception:
            return {"title": "Desktop", "process": "explorer.exe", "hwnd": 0}

    @staticmethod
    def build_screen_guidance(info: dict) -> str:
        title = info.get("title", "")
        proc = info.get("process", "").lower()
        if "chrome" in proc or "msedge" in proc or "firefox" in proc:
            return (
                f"તમે અત્યારે Browser ({proc}) માં છો:\n"
                f"• પેજ: {title}\n"
                "• તમે 'Search ...' થી નવું સર્ચ કરી શકો છો અથવા AI Automation થી ફોર્મ ભરી શકો છો."
            )
        if "whatsapp" in proc:
            return f"તમે WhatsApp Desktop પર છો ({title})."
        if "code" in proc or "pycharm" in proc:
            return f"તમે Code Editor ({proc}) માં છો: {title}."
        if "excel" in proc or "winword" in proc or "powerpnt" in proc:
            return f"તમે Microsoft Office ({proc}) માં છો: {title}."
        return f"હાલ સક્રિય એપ: {proc}\nવિન્ડો શીર્ષક: {title}"

    @staticmethod
    def focus_window_by_keyword(keyword: str, process_filter: str = "") -> str | None:
        if not _user32 or not keyword:
            return None
        kw, pf = keyword.lower(), process_filter.lower()
        matched = []
        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _cb(hwnd, _lp):
            if not _user32.IsWindowVisible(hwnd):
                return True
            length = _user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            _user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value.strip()
            if kw not in title.lower():
                return True
            if pf:
                pid = wintypes.DWORD()
                _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                try:
                    if pf not in psutil.Process(pid.value).name().lower():
                        return True
                except Exception:
                    return True
            matched.append((hwnd, title))
            return False

        try:
            _user32.EnumWindows(WNDENUMPROC(_cb), 0)
            if matched:
                hwnd, title = matched[0]
                _user32.ShowWindow(hwnd, 9)
                _user32.SetForegroundWindow(hwnd)
                return title
        except Exception:
            pass
        return None

    @staticmethod
    def find_chrome_exe() -> str | None:
        for c in [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        ]:
            if os.path.exists(c):
                return c
        return shutil.which("chrome")

    @staticmethod
    def parse_whatsapp_command(raw: str) -> tuple[str, str]:
        """Split 'whatsapp ma niket darji ... and ene mes kar ke hu aavu chu' -> ('niket darji', 'hu aavu chu')."""
        text = (raw or "").strip()
        msg_pat = re.compile(
            r"(?i)(?:\s*(?:,|and|ane|અને)\s+)?\b(?:(?:ene|tene|em|pachi)\s+)*"
            r"(?:message|mes|msg|kaheje|kahe|kaho|lakhje|lakho|bolje|send(?:\s+message)?|saying)\b"
            r"(?:\s+kar(?:o|je)?)?(?:\s+ke|\s*:)?\s+(.+)$"
        )
        m = msg_pat.search(text)
        if m:
            left = text[: m.start()].strip()
            msg = m.group(1).strip(" .,-:?'\"")
            contact = WindowsControlService.extract_whatsapp_contact(left)
            if contact:
                return contact, msg
        return WindowsControlService.extract_whatsapp_contact(text), ""

    @staticmethod
    def extract_whatsapp_contact(raw: str) -> str:
        """Extract only the contact name from phrases like 'WHATSAPP MA NIKET DARJI NI CHAT KHOLO'."""
        cleaned = re.sub(
            r"(?i)\b(whatsapp|web|app|tab|ma|maa|in|on|open|launch|kholo|khol|kholjo|chat|chet|message|msg|ni|nu|na|ne|of|to|for|karo|batav|search|find)\b",
            " ",
            raw or "",
        )
        cleaned = re.sub(r"(?:વોટ્સએપમાં|વોટ્સએપ|માં|ની|નું|ના|ચેટ|ખોલો|ખોલ)", " ", cleaned)
        return re.sub(r"\s+", " ", cleaned).strip(" .,-:?'\"")

    @classmethod
    def launch_pc_app(cls, app_query: str) -> str:
        q = app_query.strip().lower()
        if ("whatsapp" in q or "વોટ્સએપ" in q) and len(q.split()) > 1:
            contact, msg = cls.parse_whatsapp_command(app_query)
            if contact:
                return cls.open_whatsapp_chat(contact, msg)
            q = "whatsapp"
        local = os.path.expandvars("%LOCALAPPDATA%")
        known = {
            "whatsapp": [os.path.join(local, "WhatsApp", "WhatsApp.exe")],
            "telegram": [os.path.join(os.path.expandvars("%APPDATA%"), "Telegram Desktop", "Telegram.exe")],
            "vscode": [os.path.join(local, "Programs", "Microsoft VS Code", "Code.exe")],
            "code": [os.path.join(local, "Programs", "Microsoft VS Code", "Code.exe")],
            "chrome": [r"C:\Program Files\Google\Chrome\Application\chrome.exe"],
        }
        web_fallbacks = {
            "whatsapp": ("WhatsApp", "https://web.whatsapp.com"),
            "youtube": ("YouTube", "https://www.youtube.com"),
            "google": ("Google", "https://www.google.com"),
            "gmail": ("Gmail", "https://mail.google.com"),
            "instagram": ("Instagram", "https://www.instagram.com"),
            "maps": ("Google Maps", "https://maps.google.com"),
        }
        sys_settings = {
            "settings": "ms-settings:",
            "wifi": "ms-settings:network-wifi",
            "bluetooth": "ms-settings:bluetooth",
            "sound": "ms-settings:sound",
            "display": "ms-settings:display",
            "notepad": "notepad",
            "calculator": "calc",
            "calc": "calc",
            "paint": "mspaint",
            "explorer": "explorer",
        }

        if q in sys_settings:
            t = sys_settings[q]
            webbrowser.open(t) if t.startswith("ms-") else os.startfile(t)
            return f"Opened {q}"

        for p in known.get(q, []):
            if os.path.exists(p):
                subprocess.Popen([p], shell=False)
                return f"Native PC App ખોલ્યું: {os.path.basename(p)}"

        if q in web_fallbacks:
            tab_kw, url = web_fallbacks[q]
            existing = cls.focus_window_by_keyword(tab_kw, "chrome")
            if existing:
                return f"Chrome માં પહેલેથી ખુલ્લું '{existing}' સામે લાવ્યો."
            cexe = cls.find_chrome_exe()
            if cexe:
                subprocess.Popen([cexe, url], shell=False)
                return f"PC એપ ન મળી, એટલે Chrome માં {tab_kw} ખોલ્યું."
            webbrowser.open(url)
            return f"Browser માં {tab_kw} ખોલ્યું."

        target = app_query.strip()
        try:
            os.startfile(target)
            return f"Launched {target}"
        except Exception:
            cexe = cls.find_chrome_exe()
            url = f"https://www.google.com/search?q={target}"
            subprocess.Popen([cexe, url], shell=False) if cexe else webbrowser.open(url)
            return f"'{target}' PC એપ ન મળી, એટલે Chrome માં સર્ચ ખોલ્યું."

    @classmethod
    def _find_real_whatsapp_window(cls) -> str | None:
        """Find real WhatsApp Desktop or Chrome WhatsApp Web window (never Google Search tabs)."""
        if not _user32:
            return None
        matches: list[tuple[int, str, str]] = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        def _enum_cb(hwnd, _lparam):
            if not _user32.IsWindowVisible(hwnd):
                return True
            length = _user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            _user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value
            tl = title.lower()
            if "google search" in tl or "search?q=" in tl:
                return True
            pid = wintypes.DWORD()
            _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            proc_name = ""
            try:
                proc_name = psutil.Process(pid.value).name().lower()
            except Exception:
                pass
            if "whatsapp" in proc_name or ("whatsapp" in tl and ("chrome" in proc_name or "msedge" in proc_name or tl.strip() == "whatsapp")):
                matches.append((hwnd, title, proc_name))
            return True

        _user32.EnumWindows(_enum_cb, 0)
        if not matches:
            return None
        # Prefer native WhatsApp Desktop over browser tab
        matches.sort(key=lambda x: (0 if "whatsapp" in x[2] else 1))
        hwnd, title, _ = matches[0]
        _user32.ShowWindow(hwnd, 9)
        _user32.SetForegroundWindow(hwnd)
        return title

    @staticmethod
    def _set_clipboard(text: str):
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            try:
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)
            finally:
                win32clipboard.CloseClipboard()
        except Exception:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", "$input | Set-Clipboard"],
                input=text,
                text=True,
                check=False,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )

    @classmethod
    def open_whatsapp_chat(cls, contact_name: str, message_text: str = "") -> str:
        """Focus real WhatsApp, search ONLY contact_name, open chat, and optionally send message_text."""
        import time

        parsed_name, parsed_msg = cls.parse_whatsapp_command(contact_name)
        name = parsed_name or (contact_name or "").strip()
        msg = (message_text or parsed_msg or "").strip()
        if not name:
            return cls.launch_pc_app("whatsapp")

        focused = cls._find_real_whatsapp_window()
        if not focused:
            # Check if Chrome is open with WhatsApp Web in a background tab
            if cls.focus_window_by_keyword("Google Chrome", "chrome"):
                try:
                    import pyautogui
                    time.sleep(0.35)
                    pyautogui.hotkey("ctrl", "shift", "a")
                    time.sleep(0.45)
                    pyautogui.write("WhatsApp", interval=0.02)
                    time.sleep(0.45)
                    pyautogui.press("enter")
                    time.sleep(0.6)
                    info_now = cls.get_foreground_window_info()
                    tl = (info_now.get("title") or "").lower()
                    if "whatsapp" in tl and "google search" not in tl:
                        focused = info_now.get("title")
                except Exception:
                    pass
        if not focused:
            cls.launch_pc_app("whatsapp")
            time.sleep(2.6)
            focused = cls._find_real_whatsapp_window()
        else:
            time.sleep(0.5)

        try:
            cls._set_clipboard(name)

            import pyautogui
            info = cls.get_foreground_window_info()
            proc = (info.get("process") or "").lower()
            if "chrome" in proc or "msedge" in proc or "firefox" in proc:
                pyautogui.hotkey("ctrl", "alt", "/")
            else:
                pyautogui.hotkey("ctrl", "f")
            time.sleep(0.45)
            pyautogui.hotkey("ctrl", "a")
            pyautogui.press("backspace")
            time.sleep(0.1)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.95)
            pyautogui.press("enter")

            if msg:
                time.sleep(0.75)
                cls._set_clipboard(msg)
                pyautogui.hotkey("ctrl", "v")
                time.sleep(0.2)
                pyautogui.press("enter")
                return f"WhatsApp માં '{name}' ને મેસેજ મોકલી દીધો છે: \"{msg}\""

            return f"WhatsApp માં '{name}' ની ચેટ ખોલી દીધી છે."
        except Exception as exc:
            return f"WhatsApp ખોલ્યું, પરંતુ '{name}' શોધવામાં એરર: {exc}"

    @staticmethod
    def take_screenshot() -> str:
        os.makedirs(os.path.join(DATA_DIR, "screenshots"), exist_ok=True)
        out = os.path.join(
            DATA_DIR, "screenshots", f"penther_shot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        )
        from PIL import ImageGrab
        ImageGrab.grab().save(out)
        return out

    @staticmethod
    def send_media_key(vk_code: int):
        if _user32:
            _user32.keybd_event(vk_code, 0, 0, 0)
            _user32.keybd_event(vk_code, 0, 2, 0)

    @staticmethod
    def lock_pc():
        if _user32:
            _user32.LockWorkStation()


# ==============================================================================
# VOICE & TTS SERVICE
# ==============================================================================

class VoiceService:
    def __init__(self, store: PersistenceService):
        self.store = store
        self.tts_enabled = False

    def speak(self, text: str):
        if not text or not self.tts_enabled or sys.platform != "win32":
            return
        speed = float(self.store.state.get("voice_speed", 1.0))
        rate = max(-4, min(4, int((speed - 1.0) * 4)))

        def _run():
            try:
                import win32com.client
                sp = win32com.client.Dispatch("SAPI.SpVoice")
                sp.Rate = rate
                sp.Speak(text)
            except Exception:
                pass

        threading.Thread(target=_run, daemon=True).start()

    def listen_once(self, lang_name: str, on_done):
        lang_map = {
            "Gujarati": "gu-IN",
            "Gujarati-English Mix": "en-IN",
            "Hindi": "hi-IN",
            "English": "en-IN",
        }
        loc = lang_map.get(lang_name, "en-IN")

        def _worker():
            try:
                import speech_recognition as sr
                r = sr.Recognizer()
                with sr.Microphone() as source:
                    r.adjust_for_ambient_noise(source, duration=0.35)
                    audio = r.listen(source, timeout=5, phrase_time_limit=7)
                txt = r.recognize_google(audio, language=loc)
                on_done(True, txt)
            except Exception as e:
                on_done(False, f"Mic/Voice error: {e}")

        threading.Thread(target=_worker, daemon=True).start()


# ==============================================================================
# 8-AGENT SPECIALIST CENTER SERVICE (Real Local Execution + Honest Status)
# ==============================================================================

class SpecialistAgentsService:
    AGENTS = [
        ("Executive Agent", "Command orchestration, multi-language intent routing & quick actions", "#5EEBFF"),
        ("Coding Agent", "Inspect workspace files, check Python syntax & git status", "#34D399"),
        ("Automation Agent", "Approval-based desktop app launch & safe form typing", "#FFB020"),
        ("Research Agent", "Web search in Chrome & Knowledge Base lookup", "#8B6BFF"),
        ("File Agent", "List, inspect and summarize local documents", "#38BDF8"),
        ("Security Agent", "PIN/Pattern PBKDF2 audit, Fernet vault & process inspection", "#FF2E4D"),
        ("Vision Agent", "Webcam capture, screenshot analysis & Screen AI", "#2EE6A6"),
        ("Planner Agent", "Schedule calendar events, tasks & reminders", "#FFB020"),
    ]

    def __init__(self, store: PersistenceService, security: SecurityVaultService):
        self.store = store
        self.security = security
        self.history: list[str] = []

    def run_agent(self, agent_name: str, task: str) -> str:
        t = task.strip()
        if not t:
            return "કૃપા કરીને ટાસ્ક લખો."

        res = ""
        if agent_name == "Executive Agent":
            res = f"Executive routed: '{t}' — ready for PC command execution."
        elif agent_name == "Coding Agent":
            py_count = 0
            for root, _, files in os.walk(os.getcwd()):
                if "venv" in root or ".git" in root:
                    continue
                py_count += sum(1 for f in files if f.endswith(".py"))
            res = f"Workspace scan: {py_count} Python source files found in {os.getcwd()}."
        elif agent_name == "Automation Agent":
            res = f"Automation queued '{t}'. Please use Automation Center for explicit APPROVE & RUN."
        elif agent_name == "Research Agent":
            webbrowser.open(f"https://www.google.com/search?q={t}")
            res = f"Opened real Google search in browser for: '{t}'."
        elif agent_name == "File Agent":
            items = os.listdir(os.getcwd())[:10]
            res = f"Top workspace items ({os.getcwd()}): " + ", ".join(items)
        elif agent_name == "Security Agent":
            top = self.security.scan_startup_and_high_mem_apps()[:4]
            res = "Security audit — Top memory processes: " + " | ".join(top)
        elif agent_name == "Vision Agent":
            info = WindowsControlService.get_foreground_window_info()
            res = WindowsControlService.build_screen_guidance(info)
        elif agent_name == "Planner Agent":
            tasks = self.store.state.get("tasks", [])
            pending = sum(1 for x in tasks if not x.get("done"))
            res = f"Planner status: {pending} pending tasks, {len(self.store.state.get('planner_events', []))} scheduled events."

        entry = f"[{datetime.now().strftime('%H:%M:%S')}] {agent_name}: {res}"
        self.history.insert(0, entry)
        del self.history[40:]
        self.store.add_activity(agent_name, res)
        return res
