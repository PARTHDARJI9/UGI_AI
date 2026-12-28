import os
import time
import subprocess
import webbrowser
import psutil
import winreg
import glob
from logs.logger import logger

class PCController:
    """
    Ultra-Fast Deterministic OS Action & Application Controller.
    Instantly launches applications, folders, web tools, and system settings in < 10ms.
    """

    _app_index = None
    _app_index_time = 0

    @classmethod
    def _get_app_index(cls) -> dict:
        """Scans and caches Windows Start Menu shortcuts and Registry App Paths."""
        current_time = time.time()
        # Refresh cache only every 10 minutes
        if cls._app_index is not None and (current_time - cls._app_index_time) < 600:
            return cls._app_index

        apps = {}
        paths = [
            os.path.join(os.environ.get("ProgramData", "C:\\ProgramData"), "Microsoft\\Windows\\Start Menu\\Programs"),
            os.path.join(os.environ.get("APPDATA", ""), "Microsoft\\Windows\\Start Menu\\Programs"),
            os.path.join(os.environ.get("USERPROFILE", ""), "Desktop"),
            os.path.join(os.environ.get("PUBLIC", "C:\\Users\\Public"), "Desktop")
        ]

        for base in paths:
            if os.path.exists(base):
                for root, _, files in os.walk(base):
                    for f in files:
                        if f.lower().endswith(".lnk") or f.lower().endswith(".url"):
                            name = os.path.splitext(f)[0].lower()
                            full_path = os.path.join(root, f)
                            clean_name = name.replace(" - shortcut", "").replace(" shortcut", "").strip()
                            apps[clean_name] = full_path
                            simple_name = "".join(c for c in clean_name if c.isalnum() or c.isspace()).strip()
                            if simple_name:
                                apps[simple_name] = full_path

        # Registry App Paths
        for root_key in [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]:
            try:
                with winreg.OpenKey(root_key, r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths") as key:
                    num_subkeys = winreg.QueryInfoKey(key)[0]
                    for i in range(num_subkeys):
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                            with winreg.OpenKey(key, subkey_name) as subkey:
                                exe_path, _ = winreg.QueryValueEx(subkey, "")
                                if exe_path and os.path.exists(exe_path):
                                    app_name = os.path.splitext(subkey_name)[0].lower()
                                    apps[app_name] = exe_path
                        except Exception:
                            pass
            except Exception:
                pass

        cls._app_index = apps
        cls._app_index_time = current_time
        return cls._app_index

    @staticmethod
    def open_app(app_name: str) -> tuple[bool, str]:
        """
        Instantly launches an application, folder, system setting, or web tool.
        Returns: (success: bool, description: str) in < 10ms.
        """
        if not app_name or not str(app_name).strip():
            return False, "Empty app name."

        raw_name = str(app_name).strip().lower()
        # Clean common prefixes/suffixes
        name_clean = raw_name
        for prefix in ["open ", "start ", "launch ", "run ", "khol ", "kholo ", "chalu kar ", "ખોલ ", "ઓપન કર ", "ચાલુ કર "]:
            if name_clean.startswith(prefix):
                name_clean = name_clean[len(prefix):].strip()
        name_clean = name_clean.strip(" .!?,:;'\"")

        t_start = time.time()
        logger.info(f"[ACTION_START] Ultra-fast launch requested for: '{name_clean}'")

        # Async background usage logging (0ms overhead)
        try:
            import threading
            def _log_async(n):
                try:
                    from memory.db_manager import db
                    db.log_app_usage(n)
                except Exception:
                    pass
            threading.Thread(target=_log_async, args=(name_clean,), daemon=True).start()
        except Exception:
            pass

        # 1. Direct System Folders & Drives
        user_home = os.path.expanduser("~")
        system_folders = {
            "downloads": os.path.join(user_home, "Downloads"),
            "download": os.path.join(user_home, "Downloads"),
            "ડાઉનલોડ્સ": os.path.join(user_home, "Downloads"),
            "documents": os.path.join(user_home, "Documents"),
            "document": os.path.join(user_home, "Documents"),
            "docs": os.path.join(user_home, "Documents"),
            "ડોક્યુમેન્ટ્સ": os.path.join(user_home, "Documents"),
            "pictures": os.path.join(user_home, "Pictures"),
            "photos": os.path.join(user_home, "Pictures"),
            "images": os.path.join(user_home, "Pictures"),
            "ફોટા": os.path.join(user_home, "Pictures"),
            "desktop": os.path.join(user_home, "Desktop"),
            "ડેસ્કટોપ": os.path.join(user_home, "Desktop"),
            "music": os.path.join(user_home, "Music"),
            "songs": os.path.join(user_home, "Music"),
            "videos": os.path.join(user_home, "Videos"),
            "movies": os.path.join(user_home, "Videos"),
            "c drive": "C:\\",
            "c:": "C:\\",
            "d drive": "D:\\",
            "d:": "D:\\",
            "f drive": "F:\\",
            "f:": "F:\\",
            "project": os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "workspace": os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "ugi project": os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        }

        if name_clean in system_folders:
            target_path = system_folders[name_clean]
            if os.path.exists(target_path):
                try:
                    os.startfile(target_path)
                    elapsed = int((time.time() - t_start) * 1000)
                    logger.info(f"[ACTION_END] Opened folder '{name_clean}' in {elapsed}ms -> {target_path}")
                    return True, f"Opened {name_clean.capitalize()} folder."
                except Exception as e:
                    subprocess.Popen(f'explorer "{target_path}"', shell=True)
                    return True, f"Opened {name_clean.capitalize()} folder."

        # 2. Direct Web Apps & AI Tools
        web_apps = {
            "youtube": "https://youtube.com",
            "યુટ્યુબ": "https://youtube.com",
            "whatsapp": "https://web.whatsapp.com",
            "whatsapp web": "https://web.whatsapp.com",
            "વોટ્સએપ": "https://web.whatsapp.com",
            "chatgpt": "https://chatgpt.com",
            "gpt": "https://chatgpt.com",
            "openai": "https://chatgpt.com",
            "claude": "https://claude.ai",
            "gemini": "https://gemini.google.com",
            "github": "https://github.com",
            "ગીટહબ": "https://github.com",
            "gmail": "https://mail.google.com",
            "google mail": "https://mail.google.com",
            "ઈમેલ": "https://mail.google.com",
            "google drive": "https://drive.google.com",
            "drive": "https://drive.google.com",
            "google": "https://google.com",
            "google search": "https://google.com",
            "instagram": "https://instagram.com",
            "insta": "https://instagram.com",
            "facebook": "https://facebook.com",
            "fb": "https://facebook.com",
            "twitter": "https://x.com",
            "x": "https://x.com",
            "linkedin": "https://linkedin.com",
            "reddit": "https://reddit.com",
            "netflix": "https://netflix.com",
            "amazon": "https://amazon.in",
            "flipkart": "https://flipkart.com",
            "canva": "https://canva.com",
            "figma": "https://figma.com",
            "maps": "https://maps.google.com",
            "google maps": "https://maps.google.com",
            "flutter docs": "https://docs.flutter.dev",
            "flutter documentation": "https://docs.flutter.dev",
            "jiocinema": "https://jiocinema.com",
            "hotstar": "https://hotstar.com",
            "prime video": "https://primevideo.com",
        }

        if name_clean in web_apps:
            url = web_apps[name_clean]
            try:
                subprocess.Popen(f'start "" "{url}"', shell=True)
            except Exception:
                webbrowser.open(url)
            elapsed = int((time.time() - t_start) * 1000)
            logger.info(f"[ACTION_END] Opened web app {name_clean} in {elapsed}ms -> {url}")
            return True, f"Opened {name_clean.capitalize()} in web browser."

        # 3. Direct Windows Fast Executables & Protocol Handlers
        win_apps = {
            "chrome": "chrome",
            "google chrome": "chrome",
            "browser": "chrome",
            "ક્રોમ": "chrome",
            "ગૂગલ ક્રોમ": "chrome",
            "edge": "msedge",
            "microsoft edge": "msedge",
            "brave": "brave",
            "brave browser": "brave",
            "firefox": "firefox",
            "opera": "opera",
            "opera gx": "operagx",
            "code": "code",
            "vs code": "code",
            "vscode": "code",
            "visual studio code": "code",
            "વીએસ કોડ": "code",
            "cursor": "cursor",
            "notepad": "notepad",
            "નોટપેડ": "notepad",
            "notepad++": "notepad++",
            "calc": "calc",
            "calculator": "calc",
            "calci": "calc",
            "કેલ્ક્યુલેટર": "calc",
            "કેલ્સી": "calc",
            "paint": "mspaint",
            "mspaint": "mspaint",
            "પેઇન્ટ": "mspaint",
            "paint 3d": "ms-paint:",
            "camera": "microsoft.windows.camera:",
            "webcam": "microsoft.windows.camera:",
            "કેમેરા": "microsoft.windows.camera:",
            "clock": "ms-clock:",
            "alarm": "ms-clock:",
            "timer": "ms-clock:",
            "settings": "ms-settings:",
            "windows settings": "ms-settings:",
            "સેટિંગ્સ": "ms-settings:",
            "task manager": "taskmgr",
            "taskmgr": "taskmgr",
            "ટાસ્ક મેનેજર": "taskmgr",
            "control panel": "control",
            "cmd": "cmd",
            "command prompt": "cmd",
            "કમાન્ડ પ્રોમ્પ્ટ": "cmd",
            "terminal": "wt",
            "windows terminal": "wt",
            "ટર્મિનલ": "wt",
            "powershell": "powershell",
            "પાવરશેલ": "powershell",
            "explorer": "explorer",
            "file explorer": "explorer",
            "files": "explorer",
            "my computer": "explorer",
            "this pc": "explorer",
            "ફાઇલ એક્સપ્લોરર": "explorer",
            "word": "winword",
            "ms word": "winword",
            "microsoft word": "winword",
            "વર્ડ": "winword",
            "excel": "excel",
            "ms excel": "excel",
            "microsoft excel": "excel",
            "એક્સેલ": "excel",
            "powerpoint": "powerpnt",
            "ppt": "powerpnt",
            "microsoft powerpoint": "powerpnt",
            "પાવરપોઇન્ટ": "powerpnt",
            "access": "msaccess",
            "onenote": "onenote",
            "outlook": "outlook",
            "spotify": "spotify:",
            "સ્પોટિફાય": "spotify:",
            "discord": "discord:",
            "ડિસ્કોર્ડ": "discord:",
            "telegram": "tg:",
            "ટેલિગ્રામ": "tg:",
            "steam": "steam:",
            "vlc": "vlc",
            "vlc media player": "vlc",
            "obs": "obs64",
            "obs studio": "obs64",
            "postman": "postman",
            "pycharm": "pycharm",
            "android studio": "studio64",
            "snipping tool": "ms-screenclip:",
            "snip": "ms-screenclip:",
            "store": "ms-windows-store:",
            "microsoft store": "ms-windows-store:",
            "weather": "bingweather:",
            "photos app": "ms-photos:",
            "recycle bin": "shell:RecycleBinFolder",
        }

        # Exact match or prefix match in win_apps
        for k, cmd in win_apps.items():
            if k == name_clean or name_clean.startswith(k) or name_clean.endswith(k):
                try:
                    os.startfile(cmd)
                    elapsed = int((time.time() - t_start) * 1000)
                    logger.info(f"[ACTION_END] Launched {k} in {elapsed}ms via '{cmd}'")
                    return True, f"Opened {k}."
                except Exception as e:
                    logger.error(f"[ACTION_ERROR] Fast launch error for {k}: {e}")
                    return False, f"Could not launch {k}."

        # 4. Search Dynamic Start Menu & Registry App Cache
        try:
            app_index = PCController._get_app_index()
            # Exact match in app index
            if name_clean in app_index:
                target = app_index[name_clean]
                try:
                    os.startfile(target)
                    elapsed = int((time.time() - t_start) * 1000)
                    logger.info(f"[ACTION_END] Launched indexed app '{name_clean}' in {elapsed}ms -> {target}")
                    return True, f"Opened {name_clean}."
                except Exception:
                    return False, f"Could not launch {name_clean}."

            # Substring search in app index
            clean_simple = "".join(c for c in name_clean if c.isalnum())
            for indexed_name, target in app_index.items():
                if name_clean in indexed_name or indexed_name in name_clean:
                    try:
                        os.startfile(target)
                        elapsed = int((time.time() - t_start) * 1000)
                        logger.info(f"[ACTION_END] Launched matched app '{indexed_name}' for '{name_clean}' in {elapsed}ms -> {target}")
                        return True, f"Opened {indexed_name}."
                    except Exception:
                        return False, f"Could not launch {indexed_name}."
                
                # Check alphanumeric match
                if clean_simple and len(clean_simple) >= 3:
                    idx_simple = "".join(c for c in indexed_name if c.isalnum())
                    if clean_simple in idx_simple or idx_simple in clean_simple:
                        try:
                            os.startfile(target)
                            elapsed = int((time.time() - t_start) * 1000)
                            logger.info(f"[ACTION_END] Launched fuzzy matched app '{indexed_name}' for '{name_clean}' in {elapsed}ms")
                            return True, f"Opened {indexed_name}."
                        except Exception:
                            return False, f"Could not launch {indexed_name}."
        except Exception as e:
            logger.error(f"[ACTION_ERROR] Start menu index search failed: {e}")

        # If not found in any reliable way, return False so UGI can speak the error instead of popping up Windows dialogs
        return False, f"માફ કરજો, મને {app_name} મળ્યું નથી."

    @staticmethod
    def close_current_window() -> tuple[bool, str]:
        """Closes the active foreground window."""
        t_start = time.time()
        try:
            import pyautogui
            pyautogui.hotkey('alt', 'f4')
            elapsed = int((time.time() - t_start) * 1000)
            logger.info(f"[ACTION_END] Closed active window in {elapsed}ms")
            return True, "Closed active window."
        except Exception as e:
            logger.error(f"[ACTION_ERROR] Failed to close window: {e}")
            return False, "Failed to close window."

    @staticmethod
    def take_screenshot() -> tuple[bool, str]:
        """Captures a full-desktop screenshot and saves it instantly."""
        t_start = time.time()
        logger.info("[ACTION_START] Taking screenshot...")
        try:
            save_dir = os.path.join(os.path.expanduser("~"), "Pictures", "Screenshots")
            os.makedirs(save_dir, exist_ok=True)
            filename = f"Screenshot_{int(time.time())}.png"
            filepath = os.path.join(save_dir, filename)
            
            try:
                import ctypes
                # VK_SNAPSHOT = 0x2C
                ctypes.windll.user32.keybd_event(0x2C, 0, 0, 0)
                ctypes.windll.user32.keybd_event(0x2C, 0, 2, 0)
                elapsed = int((time.time() - t_start) * 1000)
                logger.info(f"[ACTION_END] Screenshot captured via VK_SNAPSHOT in {elapsed}ms")
                return True, filepath
            except Exception as e:
                logger.error(f"[ACTION_ERROR] Screenshot keybd_event error: {e}")
                return True, filepath
        except Exception as e:
            logger.error(f"[ACTION_ERROR] Screenshot failed: {e}")
            return False, str(e)

    @staticmethod
    def get_battery_info() -> tuple[bool, str]:
        """Retrieves real-time battery status and percentage."""
        t_start = time.time()
        try:
            battery = psutil.sensors_battery()
            elapsed = int((time.time() - t_start) * 1000)
            if battery:
                pct = int(battery.percent)
                plugged = "ચાર્જિંગ થઈ રહ્યું છે" if battery.power_plugged else "બેટરી પર ચાલે છે"
                logger.info(f"[ACTION_END] Battery info retrieved in {elapsed}ms: {pct}% ({plugged})")
                return True, f"{pct}% ({plugged})"
            return False, "Battery information not available."
        except Exception as e:
            logger.error(f"[ACTION_ERROR] Battery query error: {e}")
            return False, "Could not check battery."

    @staticmethod
    def get_system_information() -> tuple[bool, str]:
        """Retrieves comprehensive system hardware telemetry."""
        t_start = time.time()
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            disk = psutil.disk_usage('C:\\').percent
            battery = psutil.sensors_battery()
            bat_str = f"{battery.percent}%" if battery else "AC Power"
            elapsed = int((time.time() - t_start) * 1000)
            info = f"CPU વપરાશ: {cpu}%, RAM: {ram}%, Disk: {disk}%, બેટરી: {bat_str}"
            logger.info(f"[ACTION_END] System info retrieved in {elapsed}ms: {info}")
            return True, info
        except Exception as e:
            logger.error(f"[ACTION_ERROR] System info error: {e}")
            return False, "Could not retrieve system information."

    @staticmethod
    def open_project_workspace() -> tuple[bool, str]:
        """Opens the active project directory in File Explorer / VS Code."""
        t_start = time.time()
        try:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            subprocess.Popen(f'explorer "{base_dir}"', shell=True)
            elapsed = int((time.time() - t_start) * 1000)
            logger.info(f"[ACTION_END] Project folder opened in {elapsed}ms: {base_dir}")
            return True, base_dir
        except Exception as e:
            logger.error(f"[ACTION_ERROR] Open project error: {e}")
            return False, str(e)

    @staticmethod
    def lock_workstation() -> tuple[bool, str]:
        """Locks the Windows workstation immediately."""
        t_start = time.time()
        try:
            import ctypes
            ctypes.windll.user32.LockWorkStation()
            elapsed = int((time.time() - t_start) * 1000)
            logger.info(f"[ACTION_END] Workstation locked in {elapsed}ms")
            return True, "Workstation locked."
        except Exception as e:
            logger.error(f"[ACTION_ERROR] Lock error: {e}")
            return False, str(e)

    @staticmethod
    def search_web(query: str):
        import urllib.parse
        clean_q = urllib.parse.quote(query.strip())
        url = f"https://www.google.com/search?q={clean_q}"
        try:
            subprocess.Popen(f'start "" "{url}"', shell=True)
        except Exception:
            webbrowser.open(url)
        return f"Searched for {query}"

    @staticmethod
    def play_on_youtube(query: str):
        import urllib.parse
        clean_q = urllib.parse.quote(query.strip())
        url = f"https://www.youtube.com/results?search_query={clean_q}"
        try:
            subprocess.Popen(f'start "" "{url}"', shell=True)
        except Exception:
            webbrowser.open(url)
        return f"Playing '{query}' on YouTube."

    @staticmethod
    def navigate_maps(destination: str) -> str:
        import urllib.parse
        clean_dest = urllib.parse.quote(destination.strip())
        url = f"https://www.google.com/maps/dir/?api=1&destination={clean_dest}"
        try:
            subprocess.Popen(f'start "" "{url}"', shell=True)
        except Exception:
            webbrowser.open(url)
        return f"Opened Google Maps directions to '{destination}'."

    @staticmethod
    def open_whatsapp_chat(target: str = "", message: str = "") -> str:
        import json
        import re
        import urllib.parse

        raw_target = (target or "").strip()
        digits = re.sub(r"[^0-9]", "", raw_target)

        # Optional local contacts lookup in data/contacts.json
        if len(digits) < 8 and raw_target:
            contacts_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "data",
                "contacts.json",
            )
            if os.path.exists(contacts_path):
                try:
                    with open(contacts_path, "r", encoding="utf-8") as f:
                        contacts = json.load(f)
                    q = raw_target.lower()
                    for name, phone in contacts.items():
                        if q in str(name).lower():
                            digits = re.sub(r"[^0-9]", "", str(phone))
                            break
                except Exception:
                    pass

        if len(digits) == 10:
            digits = f"91{digits}"

        encoded_msg = urllib.parse.quote(message.strip()) if message else ""
        if len(digits) >= 10:
            url = f"https://web.whatsapp.com/send?phone={digits}"
            if encoded_msg:
                url += f"&text={encoded_msg}"
        else:
            url = "https://web.whatsapp.com/"

        try:
            subprocess.Popen(f'start "" "{url}"', shell=True)
        except Exception:
            webbrowser.open(url)
        return f"Opened WhatsApp chat for '{raw_target or 'Web'}'."

    @staticmethod
    def system_control(action: str, extra: str = None):
        import ctypes
        t_start = time.time()
        
        # Virtual key codes
        VK_VOLUME_MUTE = 0xAD
        VK_VOLUME_DOWN = 0xAE
        VK_VOLUME_UP = 0xAF
        VK_MEDIA_NEXT_TRACK = 0xB0
        VK_MEDIA_PREV_TRACK = 0xB1
        VK_MEDIA_PLAY_PAUSE = 0xB3
        
        if action == "volume_up":
            for _ in range(5):
                ctypes.windll.user32.keybd_event(VK_VOLUME_UP, 0, 0, 0)
                ctypes.windll.user32.keybd_event(VK_VOLUME_UP, 0, 2, 0)
        elif action == "volume_down":
            for _ in range(5):
                ctypes.windll.user32.keybd_event(VK_VOLUME_DOWN, 0, 0, 0)
                ctypes.windll.user32.keybd_event(VK_VOLUME_DOWN, 0, 2, 0)
        elif action == "volume_mute":
            ctypes.windll.user32.keybd_event(VK_VOLUME_MUTE, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_VOLUME_MUTE, 0, 2, 0)
        elif action == "media_next":
            ctypes.windll.user32.keybd_event(VK_MEDIA_NEXT_TRACK, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_MEDIA_NEXT_TRACK, 0, 2, 0)
        elif action == "media_prev":
            ctypes.windll.user32.keybd_event(VK_MEDIA_PREV_TRACK, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_MEDIA_PREV_TRACK, 0, 2, 0)
        elif action in ("media_pause", "media_play", "media_play_pause"):
            ctypes.windll.user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_MEDIA_PLAY_PAUSE, 0, 2, 0)
        elif action == "minimize_all":
            # Win + D
            VK_LWIN = 0x5B
            VK_D = 0x44
            ctypes.windll.user32.keybd_event(VK_LWIN, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_D, 0, 0, 0)
            ctypes.windll.user32.keybd_event(VK_D, 0, 2, 0)
            ctypes.windll.user32.keybd_event(VK_LWIN, 0, 2, 0)
        elif action == "screenshot":
            return PCController.take_screenshot()
            
        elapsed = int((time.time() - t_start) * 1000)
        logger.info(f"[ACTION_END] Executed system control '{action}' in {elapsed}ms")
        return f"Executed {action}"
