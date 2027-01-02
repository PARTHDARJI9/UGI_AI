"""WhatsApp command for PENTHER (Windows, WhatsApp Desktop & Chrome profiles).
pip install pyautogui pyperclip pygetwindow uiautomation
"""
import difflib, json, os, re, subprocess, time, urllib.parse, webbrowser

APP = r"(?:whats\s?app|વો?ટ્સ\s?(?:એ|ઍ)પ|વ્હો?ટ્સ\s?(?:એ|ઍ)પ|व्हाट्स\s?(?:ए|ऐ)प|वॉट्स\s?(?:ए|ऐ)प)"
MSG = r"(?:msg|message|massage|mesej|mes|મેસેજ|મેસ|मैसेज|मेसेज|संदेश)"
SEND = r"(?:mokal(?:o)?|mokli\s+d[eo]|lakh(?:o)?|kahi\s+d[eo]|kahe(?:je)?|kar(?:o|i\s+d[eo])?|મોકલ(?:ો)?|મોકલી\s+દે|લખ(?:ો)?|કહી\s+દે|કહેજે|કર(?:ો)?)"
KE = r"(?:\bke\b|કે)"
NE = r"(?:\bne\b|ને)"
PATTERNS = [
    # "<name> ne <text> kari ne mes mokal"
    rf"(?P<name>.+?)\s*{NE}\s+(?P<text>.+?)\s+(?:kari\s*ne|karine|એમ\s+કરીને|કરીને)\s+(?:{MSG})\s+{SEND}\s*$",
    # "<name> ne message mokal/lakh/kahi de ke <text>"
    rf"(?P<name>.+?)\s*{NE}\s*(?:{MSG}\s+)?(?:mokal(?:o)?|mokli\s+d[eo]|lakh(?:o)?|kahi\s+d[eo]|kahe(?:je)?|મોકલ(?:ો)?|મોકલી\s+દે|લખ(?:ો)?|કહી\s+દે|કહેજે)\s*{KE}\s+(?P<text>.+)",
    # "<name> ne whatsapp kar ke <text>"
    rf"(?P<name>.+?)\s*{NE}\s*{APP}\s*(?:karo|kar|કરો|કર)\s*{KE}\s+(?P<text>.+)",
    # "<name> ne msg/mes/message karo ke <text>"
    rf"(?P<name>.+?)\s*{NE}\s*{MSG}\s*(?:karo|kar do|kari do|kari de|kar|moklo|mokalo|lakh|lakho|કરી દો|કરી દે|કરો|કર|મોકલો|મોકલ|લખ|લખો)\s*{KE}\s+(?P<text>.+)",
    # Hindi: "<name> ko msg karo ki <text>"
    rf"(?P<name>.+?)\s*(?:\bko\b|को)\s*{MSG}\s*(?:karo|kar do|bhejo|bhej do|करो|कर दो|भेजो|भेज दो)\s*(?:\bki\b|\bke\b|कि|की)\s+(?P<text>.+)",
    # English: "send a message to <name> that <text>"
    rf"(?:send\s+)?(?:a\s+)?(?:{APP}\s+)?{MSG}\s+(?:to\s+)?(?P<name>.+?)\s+(?:that|saying)\s+(?P<text>.+)",
]
OPEN = rf"^\s*{APP}\s*(?:open|ઓપન|ખોલ(?:ી)?|khol(?:i)?)\s*(?:kar(?:o)?\s*(?:and|ane|અને)|kari\s*ne|karine|કરીને|ne|ને|and|ane|અને)?\s*"
LEAD = rf"^\s*(?:(?:hey\s+)?(?:penther|panther|પેન્થર)[\s,]+)?(?:{APP}\s*(?:par|pe|ma|per|પર|પે|માં|पर|पे|में)?\s*)?"


_INTERROGATIVE_CONTACTS = {"kono", "kon", "koino", "koi no", "koi", "kone", "whose", "who", "કોનો", "કોણ", "કોને", "કોઈનો"}


def parse(command):
    """Return (contact, message), or None if this is not a message command."""
    s = re.sub(OPEN, "", command.strip(), flags=re.I)
    s = re.sub(LEAD, "", s, flags=re.I)
    s = re.sub(r"^(?:માં|પર)\s*", "", s)
    if re.search(r"\b(?:aavelo|aavyo|aavya|aavela|aavi|unread|incoming|received)\b|આવેલો|આવ્યો|આવ્યા", s, flags=re.I):
        return None
    for p in PATTERNS:
        m = re.match(p, s, flags=re.I | re.S)
        if m:
            name = re.sub(rf"\s+(?:on\s+)?{APP}$", "", m["name"].strip(), flags=re.I)
            if name.strip().casefold() in _INTERROGATIVE_CONTACTS:
                return None
            return name, m["text"].strip()
    return None


def lookup(name, path=os.path.join(os.path.dirname(__file__), "contacts.json")):
    """Return (saved name, phone or "")."""
    try:
        with open(path, encoding="utf-8") as f:
            names = {a.casefold(): c for c in json.load(f) for a in [c["name"], *c.get("aliases", [])]}
        close = difflib.get_close_matches(name.casefold(), list(names), n=1, cutoff=0.8)
        if close:  # small speech mistakes such as "darje" for "darji"
            c = names[close[0]]
            return c["name"], c.get("phone", "")
    except FileNotFoundError:
        pass
    return name, ""


def _focused():
    import pygetwindow
    w = pygetwindow.getActiveWindow()
    return bool(w and "whatsapp" in w.title.lower())


def _wait_for_whatsapp(seconds=12):
    end = time.time() + seconds
    while time.time() < end:
        if _focused():
            time.sleep(1.5)
            return
        time.sleep(0.3)
    raise RuntimeError("WhatsApp window khuli nahi")


def _paste(text):
    import pyautogui, pyperclip
    if not _focused():
        raise RuntimeError("WhatsApp saame nathi, etle kai lakhyu nahi")
    pyperclip.copy(text)          # paste, so Gujarati text works
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.6)


def has_app():
    """True only when WhatsApp Desktop (EXE, UWP package, or valid handler) is actually installed."""
    import glob
    if os.path.exists(os.path.expandvars(r"%LOCALAPPDATA%\WhatsApp\WhatsApp.exe")):
        return True
    if glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Packages\*WhatsApp*")):
        return True
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"whatsapp\shell\open\command") as k:
            cmd = (winreg.QueryValueEx(k, "")[0] or "").lower()
            if cmd and "ms-windows-store" not in cmd:
                return True
    except (ImportError, OSError):
        pass
    return False


def list_chrome_profiles(local_state_path: str | None = None) -> list[dict]:
    """Read ONLY profile name, email, and folder from Chrome User Data\\Local State (never cookies/passwords)."""
    path = local_state_path or os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Local State")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        cache = (data.get("profile") or {}).get("info_cache") or {}
        out = []
        for folder, info in cache.items():
            if not isinstance(info, dict):
                continue
            out.append({
                "folder": folder,
                "name": (info.get("name") or folder).strip(),
                "email": (info.get("user_name") or "").strip(),
            })
        return out
    except Exception:
        return []


def match_chrome_profile(query: str, profiles: list[dict] | None = None) -> dict | None:
    """Match user's reply (email, profile name, folder, or 1-based number) to a Chrome profile."""
    profs = profiles if profiles is not None else list_chrome_profiles()
    q = (query or "").strip().lower()
    if not q or not profs:
        return None
    if q.isdigit():
        idx = int(q) - 1
        if 0 <= idx < len(profs):
            return profs[idx]
    for p in profs:
        if q == (p["email"] or "").lower() or q == (p["name"] or "").lower() or q == (p["folder"] or "").lower():
            return p
    for p in profs:
        if q in (p["email"] or "").lower() or q in (p["name"] or "").lower():
            return p
    return None


def format_chrome_profiles(profiles: list[dict]) -> str:
    lines = []
    for i, p in enumerate(profiles, 1):
        em = f" ({p['email']})" if p.get("email") else ""
        lines.append(f"{i}. {p['name']}{em}")
    return "\n".join(lines)


def find_whatsapp_tabs_via_uia(profiles: list[dict] | None = None) -> tuple[list[dict], int]:
    """Use UIAutomation to scan ALL tabs in ALL open Chrome windows for WhatsApp Web."""
    profs = profiles if profiles is not None else list_chrome_profiles()
    tabs: list[dict] = []
    chrome_win_count = 0
    try:
        import uiautomation as auto
        root = auto.GetRootControl()
        for win in root.GetChildren():
            wname = (getattr(win, "Name", "") or "").strip()
            if "chrome" not in wname.lower():
                continue
            chrome_win_count += 1
            matched_folder = None
            for p in profs:
                pname = (p.get("name") or "").lower()
                if pname and pname in wname.lower():
                    matched_folder = p["folder"]
                    break
            for el, _d in auto.WalkControl(win, maxDepth=10):
                ctype = (getattr(el, "ControlTypeName", "") or "").lower()
                if "tabitem" not in ctype:
                    continue
                tname = (getattr(el, "Name", "") or "").strip()
                if "whatsapp" in tname.lower():
                    tabs.append({
                        "window": win,
                        "tab": el,
                        "title": wname,
                        "tab_name": tname,
                        "profile_folder": matched_folder,
                    })
    except Exception:
        pass
    return tabs, chrome_win_count


def activate_chrome_tab(tab_info: dict):
    """Bring the existing Chrome window and WhatsApp Web tab to the front without opening a new tab."""
    win = tab_info.get("window")
    tab = tab_info.get("tab")
    try:
        if win and hasattr(win, "SetFocus"):
            win.SetFocus()
    except Exception:
        pass
    try:
        if tab:
            if hasattr(tab, "GetSelectionItemPattern"):
                tab.GetSelectionItemPattern().Select()
            elif hasattr(tab, "GetInvokePattern"):
                tab.GetInvokePattern().Invoke()
    except Exception:
        pass
    try:
        import pygetwindow
        title = tab_info.get("title") or ""
        wins = [w for w in pygetwindow.getAllWindows() if title and title in (w.title or "")]
        if wins:
            if wins[0].isMinimized:
                wins[0].restore()
            wins[0].activate()
    except Exception:
        pass


def _find_chrome_exe() -> str | None:
    from ui.penther_pc.services import WindowsControlService
    return WindowsControlService.find_chrome_exe()


def open_whatsapp_smart(profile_hint: str = "") -> tuple[str, str]:
    """Open WhatsApp Desktop if installed; otherwise resolve/open WhatsApp Web in the right Chrome profile."""
    if has_app():
        os.startfile("whatsapp:")
        return "opened", "WhatsApp Desktop app kholi didhi chhe."

    from memory.db_manager import db
    profiles = list_chrome_profiles()
    tabs, win_count = find_whatsapp_tabs_via_uia(profiles)

    if profile_hint:
        prof = match_chrome_profile(profile_hint, profiles)
        if not prof:
            return "ask_profile", f"'{profile_hint}' profile malyu nahi. Kaya Chrome ma kholu?\n{format_chrome_profiles(profiles)}"
        db.save_preference("whatsapp_chrome_profile", prof["folder"])
        for t in tabs:
            if t.get("profile_folder") == prof["folder"]:
                activate_chrome_tab(t)
                return "opened", f"{prof['name']} Chrome ma khullo WhatsApp Web tab aagal lavi didho chhe."
        open_web(profile_folder=prof["folder"])
        return "opened", f"{prof['name']} Chrome ma WhatsApp Web kholi didhu chhe."

    saved_folder = (db.get_preference("whatsapp_chrome_profile") or "").strip()
    if saved_folder:
        for t in tabs:
            if t.get("profile_folder") == saved_folder or (len(tabs) == 1 and win_count <= 1):
                activate_chrome_tab(t)
                return "opened", "Tamara pasand na Chrome ma khullo WhatsApp Web tab aagal lavi didho chhe."
        open_web(profile_folder=saved_folder)
        return "opened", "Tamara pasand na Chrome ma WhatsApp Web kholi didhu chhe."

    # No saved preference yet: check open WhatsApp tabs & open Chrome windows
    if len(tabs) == 1 and (win_count <= 1 or tabs[0].get("profile_folder")):
        activate_chrome_tab(tabs[0])
        if tabs[0].get("profile_folder"):
            db.save_preference("whatsapp_chrome_profile", tabs[0]["profile_folder"])
        return "opened", "Khullo WhatsApp Web tab aagal lavi didho chhe."

    if len(tabs) >= 2 or win_count >= 2 or len(profiles) >= 2:
        choices = format_chrome_profiles(profiles) if profiles else "Chrome profile list mali nathi."
        return "ask_profile", f"Kaya Chrome ma kholu?\n{choices}"

    # Single profile or no profile metadata -> open directly
    folder = profiles[0]["folder"] if len(profiles) == 1 else ""
    open_web(profile_folder=folder)
    return "opened", "Chrome ma WhatsApp Web kholi didhu chhe."


def _extract_unread_name_and_count(raw_item_name: str) -> str | None:
    """Extract ONLY contact/chat name and unread count; strip all message preview text."""
    text = (raw_item_name or "").strip()
    if not text or "unread" not in text.lower():
        return None
    m_cnt = re.search(r"(\d+)\s*unread", text, re.IGNORECASE)
    count = int(m_cnt.group(1)) if m_cnt else 1
    before_unread = re.split(r",?\s*(?:\d+\s*)?unread\b", text, maxsplit=1, flags=re.IGNORECASE)[0]
    name = before_unread.split(",")[0].strip(" -|:\t\n")
    name = re.sub(r"\s+\d{1,2}:\d{2}\s*(?:AM|PM)?$", "", name, flags=re.IGNORECASE).strip()
    if not name:
        return None
    return f"{name} ({count} unread)"


def read_unread_chats() -> tuple[str, list[str]]:
    """Open WhatsApp chat list and read ONLY unread contact names + counts (never opens chats or reads message text)."""
    status, msg = open_whatsapp_smart()
    if status == "ask_profile":
        return "ask_profile", [msg]
    unread: list[str] = []
    readable = False
    try:
        import uiautomation as auto
        ctrl = auto.GetForegroundControl()
        if ctrl and "whatsapp" in (getattr(ctrl, "Name", "") or "").lower():
            readable = True
            rect = getattr(ctrl, "BoundingRectangle", None)
            win_left = getattr(rect, "left", 0) if rect else 0
            win_w = max(1, (getattr(rect, "right", 1200) - win_left) if rect else 1200)
            max_list_x = win_left + int(win_w * 0.48)
            for el, _d in auto.WalkControl(ctrl, maxDepth=8):
                ctype = (getattr(el, "ControlTypeName", "") or "").lower()
                if "listitem" not in ctype:
                    continue
                er = getattr(el, "BoundingRectangle", None)
                if er and er.left > max_list_x:
                    continue
                nm = (getattr(el, "Name", "") or "").strip()
                formatted = _extract_unread_name_and_count(nm)
                if formatted:
                    unread.append(formatted)
                    if len(unread) >= 8:
                        break
    except Exception:
        pass
    if not readable:
        return "unreadable", []
    return "ok", unread


def open_web(profile_folder: str = ""):
    """Reuse the WhatsApp Web tab in Chrome (respecting profile_folder if given); open a new one only if none found."""
    from memory.db_manager import db
    folder = (profile_folder or db.get_preference("whatsapp_chrome_profile") or "").strip()
    tabs, win_count = find_whatsapp_tabs_via_uia()
    if folder:
        for t in tabs:
            if t.get("profile_folder") == folder:
                activate_chrome_tab(t)
                return
        cexe = _find_chrome_exe()
        if cexe:
            subprocess.Popen([cexe, f"--profile-directory={folder}", "https://web.whatsapp.com"], shell=False)
            _wait_for_whatsapp(30)
            time.sleep(6)
            return
    elif len(tabs) == 1 and win_count <= 1:
        activate_chrome_tab(tabs[0])
        return

    webbrowser.open("https://web.whatsapp.com")
    _wait_for_whatsapp(30)
    time.sleep(6)  # let WhatsApp Web finish loading


def _activate_whatsapp():
    """Bring the WhatsApp window to the foreground before verifying or pressing Enter."""
    try:
        import pygetwindow
        wins = [w for w in pygetwindow.getAllWindows() if "whatsapp" in (w.title or "").lower()]
        if wins:
            w = wins[0]
            if w.isMinimized:
                w.restore()
            w.activate()
            time.sleep(0.35)
    except Exception:
        pass


def verify_chat_open(saved: str, phone: str = "") -> bool:
    """Verify the opened WhatsApp chat HEADER matches the expected contact (ignores search box & chat list)."""
    if not _focused():
        return False
    tokens = [t.casefold() for t in re.split(r"\s+", (saved or "").strip()) if len(t) >= 2]
    digits = re.sub(r"\D", "", phone or "")
    tail_digits = digits[-8:] if len(digits) >= 7 else ""
    if not tokens and not tail_digits:
        return False

    def _matches(text_val: str) -> bool:
        low = (text_val or "").casefold()
        if tokens and all(re.search(rf"(?<!\w){re.escape(t)}(?!\w)", low) for t in tokens):
            return True
        if tail_digits and tail_digits in re.sub(r"\D", "", low):
            return True
        return False

    try:
        import uiautomation as auto
        ctrl = auto.GetForegroundControl()
        if ctrl:
            rect = getattr(ctrl, "BoundingRectangle", None)
            win_left = getattr(rect, "left", 0) if rect else 0
            win_top = getattr(rect, "top", 0) if rect else 0
            win_w = max(1, (getattr(rect, "right", 1200) - win_left) if rect else 1200)
            header_min_x = win_left + int(win_w * 0.25)
            header_max_y = win_top + 185

            header_texts: list[str] = []
            for el, _depth in auto.WalkControl(ctrl, maxDepth=8):
                ctype = (getattr(el, "ControlTypeName", "") or "").lower()
                # Skip search boxes and left-pane chat list items
                if "edit" in ctype or "listitem" in ctype:
                    continue
                nm = (getattr(el, "Name", "") or "").strip()
                if not nm:
                    continue
                if any(s in nm.lower() for s in ("search", "type a message", "chats")):
                    continue
                er = getattr(el, "BoundingRectangle", None)
                if er:
                    if er.left < header_min_x or er.top > header_max_y:
                        continue
                header_texts.append(nm)
                if len(header_texts) >= 25:
                    break
            if any(_matches(t) for t in header_texts):
                return True
            if _matches(" ".join(header_texts)):
                return True
    except Exception:
        pass

    try:
        import pygetwindow
        w = pygetwindow.getActiveWindow()
        title = (w.title or "") if w else ""
        # Only trust window title if it includes more than just generic "WhatsApp"
        if title.strip().lower() not in ("whatsapp", "whatsapp - google chrome") and _matches(title):
            return True
    except Exception:
        pass
    return False


def _prepare_web(saved, phone, text):
    import pyautogui
    from memory.db_manager import db
    folder = (db.get_preference("whatsapp_chrome_profile") or "").strip()
    if phone:
        digits = re.sub(r"\D", "", phone)
        url = f"https://web.whatsapp.com/send?phone={digits}&text={urllib.parse.quote(text)}"
        cexe = _find_chrome_exe() if folder else None
        if cexe and folder:
            subprocess.Popen([cexe, f"--profile-directory={folder}", url], shell=False)
        else:
            webbrowser.open(url)
        _wait_for_whatsapp(30)
        time.sleep(8)
        if not verify_chat_open(saved, phone=phone):
            raise RuntimeError(f"WhatsApp Web ma '{saved}' ni chat header verify na thai, etle mokalyu nathi.")
    else:
        open_web(profile_folder=folder)
        pyautogui.hotkey("ctrl", "alt", "/")  # WhatsApp Web chat search
        time.sleep(0.8)
        pyautogui.hotkey("ctrl", "a")
        _paste(saved)
        time.sleep(1.5)
        pyautogui.press("enter")
        time.sleep(1.2)
        if not verify_chat_open(saved):
            raise RuntimeError(f"WhatsApp Web ma '{saved}' ni sachi chat header verify na thai, etle kai lakhyu nathi.")
        _paste(text)


def open_chat(name):
    """Open a WhatsApp chat by contact name and verify its header."""
    import pyautogui
    saved, phone = lookup(name)
    if not has_app():
        if phone:
            digits = re.sub(r"\D", "", phone)
            webbrowser.open(f"https://web.whatsapp.com/send?phone={digits}")
            _wait_for_whatsapp(30)
        else:
            open_web()
            pyautogui.hotkey("ctrl", "alt", "/")
            time.sleep(0.8)
            pyautogui.hotkey("ctrl", "a")
            _paste(saved)
            time.sleep(1.5)
            pyautogui.press("enter")
            time.sleep(1.2)
        if not verify_chat_open(saved, phone=phone):
            raise RuntimeError(f"WhatsApp ma '{saved}' ni sachi chat header verify na thai.")
        return saved

    if phone:
        digits = re.sub(r"\D", "", phone)
        os.startfile(f"whatsapp://send?phone={digits}")
        _wait_for_whatsapp()
    else:
        os.startfile("whatsapp:")
        _wait_for_whatsapp()
        pyautogui.hotkey("ctrl", "f")
        time.sleep(0.6)
        pyautogui.hotkey("ctrl", "a")
        _paste(saved)
        time.sleep(1.2)
        pyautogui.press("down")
        pyautogui.press("enter")
        time.sleep(1.2)
    if not verify_chat_open(saved, phone=phone):
        raise RuntimeError(f"WhatsApp ma '{saved}' ni sachi chat header verify na thai.")
    return saved


def prepare(name, text):
    """Open the chat, verify its header matches, and type the message WITHOUT sending it."""
    import pyautogui
    saved, phone = lookup(name)
    if not has_app():
        _prepare_web(saved, phone, text)
        return saved
    if phone:                     # most reliable: opens that exact chat
        digits = re.sub(r"\D", "", phone)
        os.startfile(f"whatsapp://send?phone={digits}&text={urllib.parse.quote(text)}")
        _wait_for_whatsapp()
        if not verify_chat_open(saved, phone=phone):
            raise RuntimeError(f"WhatsApp ma '{saved}' ni sachi chat header verify na thai.")
    else:                         # search by name
        os.startfile("whatsapp:")
        _wait_for_whatsapp()
        pyautogui.hotkey("ctrl", "f")
        time.sleep(0.6)
        pyautogui.hotkey("ctrl", "a")
        _paste(saved)
        time.sleep(1.2)
        pyautogui.press("down")
        pyautogui.press("enter")  # open the first result
        time.sleep(1.2)
        if not verify_chat_open(saved):
            raise RuntimeError(f"WhatsApp ma '{saved}' ni sachi chat header verify na thai, etle kai lakhyu nathi.")
        _paste(text)
    return saved


def send(expected_name: str = ""):
    """Bring WhatsApp forward, verify chat header, then press Enter only after user confirmation."""
    import pyautogui
    _activate_whatsapp()
    if not _focused():
        raise RuntimeError("WhatsApp saame nathi, message mokalyo nahi")
    if expected_name and not verify_chat_open(expected_name):
        raise RuntimeError(f"WhatsApp ma '{expected_name}' ni chat header verify na thai, etle message mokalyo nahi")
    pyautogui.press("enter")
