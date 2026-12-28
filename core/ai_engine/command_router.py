import os
import re
import time
from datetime import datetime
from logs.logger import logger
from automation.pc_control import PCController
from core.pipeline.state_manager import AssistantState

class CommandRouter:
    """
    Ultra-Fast Local Deterministic Command Classifier & Router.
    Routes and executes all application launches, system controls, queries, and routines
    in < 10ms with zero cloud latency.
    """

    # Comprehensive dictionary of direct standalone app / folder / tool keywords
    STANDALONE_APPS = {
        # Browsers & Core
        "chrome": "chrome",
        "google chrome": "google chrome",
        "browser": "chrome",
        "ક્રોમ": "chrome",
        "ગૂગલ ક્રોમ": "google chrome",
        "edge": "edge",
        "microsoft edge": "microsoft edge",
        "brave": "brave",
        "brave browser": "brave",
        "firefox": "firefox",
        "opera": "opera",
        "opera gx": "opera gx",

        # Development & Editors
        "code": "code",
        "vs code": "vs code",
        "vscode": "vscode",
        "visual studio code": "visual studio code",
        "વીએસ કોડ": "vs code",
        "cursor": "cursor",
        "notepad": "notepad",
        "નોટપેડ": "notepad",
        "notepad++": "notepad++",
        "pycharm": "pycharm",
        "android studio": "android studio",
        "postman": "postman",

        # Utilities & System Tools
        "calc": "calc",
        "calculator": "calculator",
        "calci": "calculator",
        "કેલ્ક્યુલેટર": "calculator",
        "કેલ્સી": "calculator",
        "paint": "paint",
        "mspaint": "paint",
        "પેઇન્ટ": "paint",
        "paint 3d": "paint 3d",
        "camera": "camera",
        "webcam": "camera",
        "કેમેરા": "camera",
        "clock": "clock",
        "alarm": "clock",
        "timer": "clock",
        "settings": "settings",
        "windows settings": "settings",
        "સેટિંગ્સ": "settings",
        "task manager": "task manager",
        "taskmgr": "task manager",
        "ટાસ્ક મેનેજર": "task manager",
        "control panel": "control panel",
        "cmd": "cmd",
        "command prompt": "cmd",
        "કમાન્ડ પ્રોમ્પ્ટ": "cmd",
        "terminal": "terminal",
        "windows terminal": "terminal",
        "ટર્મિનલ": "terminal",
        "powershell": "powershell",
        "પાવરશેલ": "powershell",
        "explorer": "explorer",
        "file explorer": "explorer",
        "files": "explorer",
        "my computer": "explorer",
        "this pc": "explorer",
        "ફાઇલ એક્સપ્લોરર": "explorer",
        "recycle bin": "recycle bin",
        "trash": "recycle bin",

        # Office & Productivity
        "word": "word",
        "ms word": "word",
        "microsoft word": "word",
        "વર્ડ": "word",
        "excel": "excel",
        "ms excel": "excel",
        "microsoft excel": "excel",
        "એક્સેલ": "excel",
        "powerpoint": "powerpoint",
        "ppt": "powerpoint",
        "microsoft powerpoint": "powerpoint",
        "પાવરપોઇન્ટ": "powerpoint",
        "access": "access",
        "onenote": "onenote",
        "outlook": "outlook",

        # Media, Social & Chat
        "spotify": "spotify",
        "સ્પોટિફાય": "spotify",
        "youtube": "youtube",
        "yt": "youtube",
        "યુટ્યુબ": "youtube",
        "whatsapp": "whatsapp",
        "wa": "whatsapp",
        "વોટ્સએપ": "whatsapp",
        "telegram": "telegram",
        "tg": "telegram",
        "ટેલિગ્રામ": "telegram",
        "discord": "discord",
        "ડિસ્કોર્ડ": "discord",
        "steam": "steam",
        "vlc": "vlc",
        "vlc media player": "vlc",
        "obs": "obs",
        "obs studio": "obs studio",

        # Web AI & Portals
        "chatgpt": "chatgpt",
        "gpt": "chatgpt",
        "openai": "chatgpt",
        "claude": "claude",
        "gemini": "gemini",
        "github": "github",
        "ગીટહબ": "github",
        "gmail": "gmail",
        "email": "gmail",
        "ઈમેલ": "gmail",
        "instagram": "instagram",
        "insta": "instagram",
        "facebook": "facebook",
        "fb": "facebook",
        "twitter": "twitter",
        "x": "twitter",
        "linkedin": "linkedin",
        "reddit": "reddit",
        "netflix": "netflix",
        "amazon": "amazon",
        "flipkart": "flipkart",
        "canva": "canva",
        "figma": "figma",
        "maps": "maps",
        "google maps": "maps",

        # Folders
        "downloads": "downloads",
        "download": "downloads",
        "ડાઉનલોડ્સ": "downloads",
        "documents": "documents",
        "docs": "documents",
        "ડોક્યુમેન્ટ્સ": "documents",
        "pictures": "pictures",
        "photos": "pictures",
        "images": "pictures",
        "ફોટા": "pictures",
        "desktop": "desktop",
        "ડેસ્કટોપ": "desktop",
        "music": "music",
        "songs": "music",
        "videos": "videos",
        "movies": "videos",
        "c drive": "c drive",
        "d drive": "d drive",
        "f drive": "f drive",
    }

    # Transliterated pronunciation mapping in natural Gujarati script
    GUJARATI_SPEECH_NAMES = {
        "notepad": "નોટપેડ",
        "chrome": "ક્રોમ",
        "google chrome": "ગૂગલ ક્રોમ",
        "calculator": "કેલ્ક્યુલેટર",
        "calc": "કેલ્ક્યુલેટર",
        "calci": "કેલ્ક્યુલેટર",
        "code": "વીએસ કોડ",
        "vscode": "વીએસ કોડ",
        "vs code": "વીએસ કોડ",
        "visual studio code": "વીએસ કોડ",
        "cursor": "કર્સર એડિટર",
        "paint": "પેઇન્ટ",
        "mspaint": "પેઇન્ટ",
        "paint 3d": "પેઇન્ટ થ્રી ડી",
        "camera": "કેમેરા",
        "clock": "ઘડિયાળ",
        "settings": "સેટિંગ્સ",
        "task manager": "ટાસ્ક મેનેજર",
        "taskmgr": "ટાસ્ક મેનેજર",
        "control panel": "કંટ્રોલ પેનલ",
        "explorer": "ફાઇલ એક્સપ્લોરર",
        "file explorer": "ફાઇલ એક્સપ્લોરર",
        "files": "ફાઇલ એક્સપ્લોરર",
        "spotify": "સ્પોટિફાય",
        "youtube": "યૂટ્યુબ",
        "whatsapp": "વ્હોટ્સએપ",
        "telegram": "ટેલિગ્રામ",
        "discord": "ડિસ્કોર્ડ",
        "steam": "સ્ટીમ",
        "vlc": "વીએલસી પ્લેયર",
        "obs": "ઓબીએસ સ્ટુડિયો",
        "terminal": "ટર્મિનલ",
        "cmd": "કમાન્ડ પ્રોમ્પ્ટ",
        "powershell": "પાવરશેલ",
        "word": "માઇક્રોસોફ્ટ વર્ડ",
        "excel": "માઇક્રોસોફ્ટ એક્સેલ",
        "powerpoint": "પાવરપોઇન્ટ",
        "edge": "માઇક્રોસોફ્ટ એજ",
        "brave": "બ્રેવ બ્રાઉઝર",
        "firefox": "ફાયરફોક્સ",
        "opera": "ઓપેરા",
        "chatgpt": "ચેટ જીપીટી",
        "claude": "ક્લોડ એઆઈ",
        "gemini": "જેમિની એઆઈ",
        "github": "ગીટહબ",
        "gmail": "જીમેલ",
        "instagram": "ઇન્સ્ટાગ્રામ",
        "facebook": "ફેસબુક",
        "twitter": "ટ્વિટર",
        "linkedin": "લિન્ક્ડઇન",
        "netflix": "નેટફ્લિક્સ",
        "amazon": "એમેઝોન",
        "flipkart": "ફ્લિપકાર્ટ",
        "canva": "કેન્વા",
        "figma": "ફિગ્મા",
        "maps": "ગૂગલ મેપ્સ",
        "downloads": "ડાઉનલોડ્સ ફોલ્ડર",
        "documents": "ડોક્યુમેન્ટ્સ ફોલ્ડર",
        "pictures": "પિક્ચર્સ ફોલ્ડર",
        "desktop": "ડેસ્કટોપ",
        "music": "મ્યુઝિક ફોલ્ડર",
        "videos": "વિડીયો ફોલ્ડર",
        "c drive": "સી ડ્રાઇવ",
        "d drive": "ડી ડ્રાઇવ",
        "f drive": "એફ ડ્રાઇવ",
        "project": "પ્રોજેક્ટ ફોલ્ડર",
        "workspace": "પ્રોજેક્ટ ફોલ્ડર",
    }

    @classmethod
    def get_speech_name(cls, app_key: str) -> str:
        """Returns clean Gujarati pronunciation string for an app."""
        k = str(app_key).lower().strip()
        return cls.GUJARATI_SPEECH_NAMES.get(k, app_key)

    @classmethod
    def process_offline_command(cls, text: str, state_manager=None):
        """
        Evaluates if text is an application launch, system command, query, or routine.
        Executes using ToolManager in < 10ms with zero cloud lag.
        Returns: list[str] (for multi-step verification) or str, or None if deep conversational AI is needed.
        """
        if not text or not str(text).strip():
            return None

        t_start = time.time()
        text_clean = str(text).strip()
        logger.info(f"[ROUTER_START] Evaluating command: '{text_clean}'")

        # 1. Strip common wake words and pleasantries from beginning
        wake_prefixes = [
            "hey ugi", "hey jarvis", "ugi", "jarvis", "hey parth", "parth", 
            "hello ugi", "hi ugi", "hello jarvis", "hi jarvis",
            "please", "pls", "can you", "could you", "just", "bro", "boss",
            "પ્લીઝ", "જરા", "બોસ"
        ]
        cleaned_lower = text_clean.lower()
        changed = True
        while changed:
            changed = False
            for wp in wake_prefixes:
                if cleaned_lower.startswith(wp):
                    cleaned_lower = cleaned_lower[len(wp):].strip()
                    while cleaned_lower and cleaned_lower[0] in [",", ".", "!", "-", " "]:
                        cleaned_lower = cleaned_lower[1:].strip()
                    changed = True

        cleaned_lower = cleaned_lower.strip(" .!?,:;'\"")

        if not cleaned_lower:
            return "હા બોસ, હું સાંભળી રહ્યો છું. બોલો શું કામ છે?"

        # --- 2. DIRECT STANDALONE APPS & TOOLS (HIGHEST PRIORITY: < 1ms) ---
        app_prefixes = ["open ", "opan ", "start ", "launch ", "ખોલો ", "ઓપન કર ", "ચાલુ કર ", "ખુલો ", "ઓપન "]
        app_suffixes = [" ખોલ", " ઓપન કર", " ચાલુ કર", " ખોલો", " ઓપન કરો"]
        
        stripped_app = cleaned_lower
        for ap in app_prefixes:
            if stripped_app.startswith(ap):
                stripped_app = stripped_app[len(ap):].strip()
        for asf in app_suffixes:
            if stripped_app.endswith(asf):
                stripped_app = stripped_app[:-len(asf)].strip()

        if stripped_app in cls.STANDALONE_APPS or cleaned_lower in cls.STANDALONE_APPS:
            target_key = stripped_app if stripped_app in cls.STANDALONE_APPS else cleaned_lower
            target_app = cls.STANDALONE_APPS[target_key]
            speech_app = cls.get_speech_name(target_app)
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, f"Launching {target_app}")
            
            # Use ToolManager instead of PCController directly for verification
            from core.tool_manager.manager import tool_manager
            # We want UI to show "EXECUTING" then success. We return a list to indicate multiple steps.
            # Actually, to make it speak first, then execute, we must return a special structure or just do it here.
            # If we do it here synchronously, it blocks. But since we are in ThreadPoolExecutor, it's fine.
            # But we want to speak "હા બોસ..." BEFORE it finishes executing.
            
            # Since pipeline handles speaking, if we return a list, pipeline should speak first item, then execute?
            # No, if we execute here, pipeline doesn't know. 
            
            # Let's change the pattern: CommandRouter just detects intent and returns the tool name + kwargs.
            # Wait, that requires rewriting pipeline manager.
            
            # For simplicity, if we return a list ["હા બોસ...", lambda: execute, "નોટપેડ ઓપન..."], pipeline can run it.
            return [
                f"હા બોસ, હું {speech_app} ઓપન કરું છું.",
                {"tool": "open_app", "kwargs": {"app_name": target_app}, "success_msg": f"{speech_app} ઓપન થઈ ગયું છે.", "error_msg": f"માફ કરજો બોસ, {speech_app} ખોલવામાં મુશ્કેલી આવી."}
            ]

        # --- 3. SCREENSHOT COMMAND ---
        if any(w in cleaned_lower for w in ["screenshot", "capture screen", "screen shot", "સ્ક્રીનશોટ", "સ્ક્રીન શૉટ", "સ્ક્રીન કેપ્ચર"]):
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, "Taking Screenshot")
            return [
                "હા બોસ, હું સ્ક્રીનશોટ લઈ રહ્યો છું.",
                {"tool": "take_screenshot", "kwargs": {}, "success_msg": "સ્ક્રીનશોટ સેવ થઈ ગયો છે.", "error_msg": "માફ કરજો બોસ, સ્ક્રીનશોટ લેવામાં કોઈ સમસ્યા આવી."}
            ]

        # --- 4. BATTERY QUERY ---
        if re.search(r"\b(?:battery|battery level|battery percentage|charge|charging)\b", cleaned_lower) or any(w in cleaned_lower for w in ["બેટરી", "કેટલી બેટરી"]):
            if state_manager:
                state_manager.transition_to(AssistantState.PROCESSING, "Checking Battery")
            ok, info = PCController.get_battery_info()
            elapsed = int((time.time() - t_start) * 1000)
            logger.info(f"[ROUTER_END] Battery checked in {elapsed}ms: {info}")
            return f"હા બોસ, અત્યારે બેટરી {info} છે."

        # --- 5. SYSTEM INFORMATION ---
        if re.search(r"\b(?:system info|system information|cpu|ram|hardware|memory status)\b", cleaned_lower) or any(w in cleaned_lower for w in ["સિસ્ટમ ઇન્ફો", "સિસ્ટમ સ્ટેટસ", "સીપીયુ વપરાશ", "રેમ વપરાશ"]):
            if state_manager:
                state_manager.transition_to(AssistantState.PROCESSING, "Querying System Info")
            ok, info = PCController.get_system_information()
            elapsed = int((time.time() - t_start) * 1000)
            logger.info(f"[ROUTER_END] System info in {elapsed}ms")
            return f"હા બોસ, સિસ્ટમ સ્ટેટસ આ મુજબ છે: {info}"

        # --- 6. OPEN PROJECT WORKSPACE ---
        if any(w in cleaned_lower for w in ["open my project", "open project", "open workspace", "પ્રોજેક્ટ ખોલ", "પ્રોજેક્ટ ઓપન કર", "કોડ પ્રોજેક્ટ"]):
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, "Opening Project")
            ok, path = PCController.open_project_workspace()
            elapsed = int((time.time() - t_start) * 1000)
            logger.info(f"[ROUTER_END] Project opened in {elapsed}ms")
            return "હા બોસ, મેં આપણો પ્રોજેક્ટ ફોલ્ડર ઓપન કરી દીધો છે."

        # --- 7. LOCK PC ---
        if re.search(r"\b(?:lock pc|lock computer|lock workstation|lock pc now)\b", cleaned_lower) or any(w in cleaned_lower for w in ["પીસી લોક", "કમ્પ્યુટર લોક", "લોક કર"]):
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, "Locking PC")
            PCController.lock_workstation()
            elapsed = int((time.time() - t_start) * 1000)
            logger.info(f"[ROUTER_END] Lock workstation in {elapsed}ms")
            return "હા બોસ, વર્કસ્ટેશન લોક કરી દીધું છે."

        # --- 8. VOLUME CONTROLS ---
        if any(w in cleaned_lower for w in ["volume up", "sound up", "avaj vadhar", "અવાજ વધાર"]):
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, "Volume Up")
            PCController.system_control("volume_up")
            return "હા બોસ, અવાજ વધાર્યો છે."
        if any(w in cleaned_lower for w in ["volume down", "sound down", "avaj ghatad", "avaj ocho", "અવાજ ઓછો"]):
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, "Volume Down")
            PCController.system_control("volume_down")
            return "હા બોસ, અવાજ ઓછો કર્યો છે."
        if re.search(r"\b(?:volume mute|mute|unmute|sound mute)\b", cleaned_lower) or any(w in cleaned_lower for w in ["avaj bandh", "અવાજ બંધ", "મ્યુટ"]):
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, "Mute Volume")
            PCController.system_control("volume_mute")
            return "હા બોસ, અવાજ મ્યુટ કર્યો છે."

        # --- 9. WINDOW CONTROLS ---
        if any(w in cleaned_lower for w in ["close window", "close app", "close current window", "વિન્ડો બંધ", "એપ બંધ", "બંધ કર"]):
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, "Closing Window")
            PCController.close_current_window()
            return "હા બોસ, વિન્ડો બંધ કરી દીધી છે."

        if any(w in cleaned_lower for w in ["minimize all", "minimize", "show desktop", "મિનિમાઇઝ", "બધી વિન્ડો મિનિમાઇઝ", "ડેસ્કટોપ બતાવો"]):
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, "Minimizing All Windows")
            PCController.system_control("minimize_all")
            return "હા બોસ, બધી વિન્ડો મિનિમાઇઝ કરી દીધી છે."

        # --- 9. TIME & DATE ---
        if any(w in cleaned_lower for w in ["time", "ketla vagya", "ક્યા ટાઈમ", "સમય", "ટાઈમ", "what time", "what's the time", "વાગ્યા"]):
            now = datetime.now().strftime("%I:%M %p")
            return f"હા બોસ, અત્યારે {now} વાગ્યા છે."
        if any(w in cleaned_lower for w in ["date", "tarikh", "aaje kai tarikh", "તારીખ", "what is today", "what's today", "આજની તારીખ"]):
            now = datetime.now().strftime("%d %B %Y")
            return f"હા બોસ, આજે {now} તારીખ છે."

        # --- 9B. MEDIA PLAYBACK, GOOGLE MAPS & WHATSAPP CHAT ---
        if any(k in cleaned_lower for k in ["next song", "ગીત બદલ", "આગળનું ગીત", "अगला गाना"]):
            PCController.system_control("media_next")
            return "હા બોસ, આગળનું ગીત વગાડ્યું છે."
        if any(k in cleaned_lower for k in ["previous song", "પાછળનું ગીત", "જૂનું ગીત", "पिछला गाना"]):
            PCController.system_control("media_prev")
            return "હા બોસ, પાછળનું ગીત વગાડ્યું છે."
        if any(k in cleaned_lower for k in ["pause music", "ગીત રોક", "મ્યુઝિક રોક", "गाना रोको"]):
            PCController.system_control("media_pause")
            return "હા બોસ, સંગીત રોકી દીધું છે."

        if any(k in cleaned_lower for k in ["navigate", "રસ્તો બતાવ", "જવાનો રસ્તો", "रास्ता बताओ"]):
            dest = re.sub(
                r"\b(navigate|to|route|google|maps|in|on|show|me|directions)\b",
                " ",
                cleaned_lower,
                flags=re.IGNORECASE,
            )
            dest = re.sub(r"(મને|નો|ના|નું|રસ્તો બતાવો|રસ્તો બતાવ|જવાનો રસ્તો|રસ્તો|ગૂગલ મેપ્સ|માં|રાસ્તા બતાઓ|रास्ता बताओ)", " ", dest)
            dest = re.sub(r"\s+", " ", dest).strip()
            if dest:
                PCController.navigate_maps(dest)
                return f"હા બોસ, Google Maps માં {dest} નો રસ્તો ખોલ્યો છે."

        if ("whatsapp" in cleaned_lower or "વોટ્સએપ" in cleaned_lower or "व्हाट्सएप" in cleaned_lower) and any(
            k in cleaned_lower for k in ["chat", "ચેટ", "send", "મોકલ", "ni ", "ની ", "भेजो"]
        ):
            msg = ""
            quote_m = re.search(r"""['"]([^'"]+)['"]""", raw_text)
            if quote_m:
                msg = quote_m.group(1).strip()
            target = re.sub(
                r"\b(open|my|whatsapp|and|chat|khol|kholo|send|message|to|ma|ni|ne|on|in|please)\b",
                " ",
                raw_text,
                flags=re.IGNORECASE,
            )
            target = re.sub(
                r"(મારું|મારા|વોટ્સએપ|અને|માં|ની|ને|ચેટ|ખોલો|ખોલ|મેસેજ|મોકલો|મોકલ|खोलो|खोल|व्हाट्सएप|में|की|चैट|भेजो)",
                " ",
                target,
            )
            if msg:
                target = target.replace(msg, "").replace("'", "").replace('"', "")
            target = re.sub(r"\s+", " ", target).strip()
            PCController.open_whatsapp_chat(target, msg)
            if target:
                return f"હા બોસ, WhatsApp માં {target} ની ચેટ ખોલી છે."
            return "હા બોસ, WhatsApp Web ખોલ્યું છે."

        # --- 10. WEB SEARCH & YOUTUBE ---
        m_search = re.match(r"^(?:search|google|search for|search google for|search on google|શોધો|શોધ)\s+(.+)$", cleaned_lower, re.IGNORECASE)
        if m_search:
            query = m_search.group(1).strip()
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, f"Searching {query}")
            return [
                f"હા બોસ, હું Google પર '{query}' સર્ચ કરું છું.",
                {"tool": "search_web", "kwargs": {"query": query}, "success_msg": f"Google પર '{query}' સર્ચ કર્યું છે.", "error_msg": "માફ કરજો બોસ, સર્ચ કરવામાં સમસ્યા આવી."}
            ]

        # Check if user wants to play a song/video on YouTube vs just open YouTube
        is_youtube_action = any(cleaned_lower == f"youtube {action}" or cleaned_lower == f"{action} youtube" 
                               for action in ["open", "khol", "kholo", "chalu kar", "chalu karo", "start", "launch", "ખોલ", "ખોલો", "ચાલુ કર", "ચાલુ કરો", "ઓપન કર", "ઓપન કરો", "open kar", "open karo"])
        
        if not is_youtube_action:
            m_play = re.match(r"^(?:play|youtube|vagad|vagaad|વગાડ|લગાવ|પ્લે કર)\s+(.+)$", cleaned_lower, re.IGNORECASE)
            if not m_play:
                m_play = re.match(r"^(.+?)\s+(?:play|vagad|vagaad|વગાડ|લગાવ|પ્લે કર|song)$", cleaned_lower, re.IGNORECASE)

            if m_play:
                song_query = m_play.group(1).strip()
                # Clean filler words
                song_query = re.sub(r"\b(on youtube|youtube par|songs|song|ગીત|ગાના|please)\b", "", song_query, flags=re.IGNORECASE).strip()
                # Remove extra spaces left by replacement
                song_query = re.sub(r"\s+", " ", song_query).strip()
                
                # Check if song query is just an open action
                action_words = ["chalu kar", "chalu karo", "open", "khol", "kholo", "start", "launch", "run", "ખોલ", "ખોલો", "ચાલુ કર", "ચાલુ કરો", "ઓપન કર", "ઓપન કરો"]
                if song_query in action_words or not song_query:
                    is_youtube_action = True
                elif song_query not in ["youtube", "યુટ્યુબ"]:
                    if state_manager:
                        state_manager.transition_to(AssistantState.EXECUTING, f"Playing {song_query}")
                    return [
                        f"હા બોસ, હું YouTube પર '{song_query}' ચાલુ કરું છું.",
                        {"tool": "play_on_youtube", "kwargs": {"query": song_query}, "success_msg": f"'{song_query}' YouTube પર ચાલુ કર્યું છે.", "error_msg": "માફ કરજો બોસ, YouTube ચાલુ કરવામાં સમસ્યા આવી."}
                    ]

        # --- 11. APPLICATION / FOLDER / TOOL OPENING (ULTRA-FAST INSTANT RESOLUTION) ---
        
        # A. Check standalone app keyword match (e.g. typing just "chrome", "notepad", "calculator", "youtube", "downloads", etc.)
        if cleaned_lower in cls.STANDALONE_APPS:
            target_app = cls.STANDALONE_APPS[cleaned_lower]
            if state_manager:
                state_manager.transition_to(AssistantState.EXECUTING, f"Launching {target_app}")
            ok, res_str = PCController.open_app(target_app)
            speech_app = cls.get_speech_name(target_app)
            elapsed = int((time.time() - t_start) * 1000)
            logger.info(f"[ROUTER_END] Direct app '{target_app}' launched in {elapsed}ms")
            if ok:
                return f"હા બોસ, હું {speech_app} ઓપન કરું છું."
            return f"માફ કરજો બોસ, {speech_app} ખોલવામાં મુશ્કેલી આવી."

        # B. Check phrases with prefixes/suffixes: "open chrome", "kholo notepad", "notepad khol ne", "start vs code", "open kar chrome", etc.
        open_patterns = [
            r"^(?:open|launch|start|run|kholo|khol|chalu kar|chalu karo|start kar|start karo|open kar|open karo|play|visit|go to|ખોલ|ખોલો|ચાલુ કર|ચાલુ કરો|ઓપન કર|ઓપન કરો|પ્લીઝ ઓપન|please open|can you open|just open)\s+(.+)$",
            r"^(.+?)\s+(?:open|khol|kholo|khol ne|kholje|kholi aapo|kholi de|chalu kar|chalu karo|chalu kar ne|chalu kari de|start kar|start karo|open kar|open karo|open kari aapo|open kari de|ખોલ|ખોલો|ખોલ ને|ખોલી આપો|ખોલી દે|ચાલુ કર|ચાલુ કરો|ચાલુ કર ને|ચાલુ કરી દે|ઓપન કર|ઓપન કરો)$"
        ]

        app_target = None
        for pat in open_patterns:
            m = re.match(pat, cleaned_lower, re.IGNORECASE)
            if m:
                app_target = m.group(1).strip()
                break

        if app_target or is_youtube_action:
            if is_youtube_action:
                app_target = "youtube"
            else:
                # Clean common filler words
                for fw in ["please", "pls", "ne", "kar", "karo", "de", "aapo", "ને", "કરી આપ", "કરી દે", "પ્લીઝ", "જલ્દી", "fast", "app", "application", "એપ"]:
                    if app_target.endswith(" " + fw):
                        app_target = app_target[:-len(" " + fw)].strip()
                    if app_target.startswith(fw + " "):
                        app_target = app_target[len(fw + " "):].strip()
                
                app_target = re.sub(r"[.!?,:;'\"']", "", app_target).strip()

            if app_target:
                # Check mapped standalone apps first
                resolved_app = cls.STANDALONE_APPS.get(app_target, app_target)
                if state_manager:
                    state_manager.transition_to(AssistantState.EXECUTING, f"Launching {resolved_app}")
                speech_app = cls.get_speech_name(resolved_app)
                return [
                    f"હા બોસ, હું {speech_app} ઓપન કરું છું.",
                    {"tool": "open_app", "kwargs": {"app_name": resolved_app}, "success_msg": f"{speech_app} ઓપન થઈ ગયું છે.", "error_msg": f"માફ કરજો બોસ, {speech_app} ખોલવામાં મુશ્કેલી આવી."}
                ]

        # --- 12. GREETINGS & CASUAL STATEMENTS ---
        punct_clean = re.sub(r"[?!.,]", "", cleaned_lower).strip()
        if punct_clean in ["hello", "hi", "hey", "hello ugi", "hi ugi", "kem cho", "kem chho", "how are you", "મજામાં", "કેમ છો", "નમસ્તે", "જય શ્રી કૃષ્ણ", "જય માતાજી"]:
            return "હા બોસ, હું એકદમ મજામાં છું! બોલો, આજે હું તમારી શું મદદ કરું?"

        if punct_clean in ["what can you do", "help", "tamhe su kari sako", "તમે શું કરી શકો"]:
            return "હા બોસ, હું તમારા કમ્પ્યુટરની એપ્સ ખોલી શકું છું, ગૂગલ સર્ચ, યુટ્યુબ મ્યુઝિક, સ્ક્રીનશોટ, બેટરી અને સિસ્ટમ કંટ્રોલ કરી શકું છું તથા કોઈપણ સવાલના જવાબ આપી શકું છું."

        if punct_clean in ["who are you", "tamhe kon cho", "tamaru naam su che", "તમે કોણ છો", "તમારું નામ શું છે"]:
            return "હા બોસ, હું UGI (Ultimate Gujarati Intelligence) છું - તમારો પર્સનલ AI આસિસ્ટન્ટ. હું તમારા બધા જ કમાન્ડ્સ ફોલો કરવા તૈયાર છું."

        if any(w in punct_clean for w in ["thank you", "thanks", "aabhar", "dhanyawad", "આભાર", "ધન્યવાદ", "થેંક યુ"]):
            return "તમારો ખૂબ ખૂબ આભાર બોસ! હું હંમેશા તમારી સેવામાં હાજર છું."

        if any(w in punct_clean for w in ["good morning", "શુભ સવાર", "ગુડ મોર્નિંગ", "શુભ પ્રભાત"]):
            return "શુભ સવાર બોસ! તમારો આજનો દિવસ ખૂબ સરસ રહે. બોલો, આજે શું કરવું છે?"

        if any(w in punct_clean for w in ["good afternoon", "ગુડ આફ્ટરનૂન"]):
            return "શુભ બપોર બોસ! બોલો, હું તમારી શું મદદ કરું?"

        if any(w in punct_clean for w in ["good evening", "ગુડ ઇવનિંગ", "શુભ સાંજ"]):
            return "શુભ સાંજ બોસ! આજના કામ માટે હું તૈયાર છું. બોલો શું મદદ જોઈએ છે?"

        if any(w in punct_clean for w in ["good night", "શુભ રાત્રી", "ગુડ નાઇટ"]):
            return "શુભ રાત્રી બોસ! મીઠી ઊંઘ લો, હું સિસ્ટમ સ્ટેન્ડબાય પર રાખું છું."

        # --- 13. NOT DETERMINISTIC: Hand off to conversational AI ---
        elapsed = int((time.time() - t_start) * 1000)
        logger.info(f"[ROUTER_END] Non-deterministic query in {elapsed}ms -> Routing to AI Brain.")
        return None
