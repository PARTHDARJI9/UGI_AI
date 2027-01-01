"""WhatsApp command for PENTHER (Windows, WhatsApp Desktop).
pip install pyautogui pyperclip pygetwindow
"""
import difflib, json, os, re, time, urllib.parse, webbrowser

APP = r"(?:whats\s?app|વો?ટ્સ\s?(?:એ|ઍ)પ|વ્હો?ટ્સ\s?(?:એ|ઍ)પ|व्हाट्स\s?(?:ए|ऐ)प|वॉट्स\s?(?:ए|ऐ)प)"
MSG = r"(?:msg|message|massage|mesej|મેસેજ|मैसेज|मेसेज|संदेश)"
SEND = r"(?:moklo|mokalo|mokal|mokli\s+d[eo]|મોકલો|મોકલ|મોકલી\s+દે)"
KE = r"(?:\bke\b|કે)"
NE = r"(?:\bne\b|ને)"
PATTERNS = [
    # "<name> ne <text> kari ne mes mokal"
    rf"(?P<name>.+?)\s*{NE}\s+(?P<text>.+?)\s+(?:kari\s*ne|karine|એમ\s+કરીને|કરીને)\s+(?:{MSG}|mes|મેસ)\s+{SEND}\s*$",
    # "<name> ne message mokal ke <text>"
    rf"(?P<name>.+?)\s*{NE}\s*(?:{MSG}|mes)\s*{SEND}\s*{KE}\s+(?P<text>.+)",
    # "<name> ne whatsapp kar ke <text>"
    rf"(?P<name>.+?)\s*{NE}\s*{APP}\s*(?:karo|kar|કરો|કર)\s*{KE}\s+(?P<text>.+)",
    # Gujarati / romanised: "<name> ne msg karo ke <text>"
    rf"(?P<name>.+?)\s*(?:\bne\b|ને)\s*{MSG}\s*(?:karo|kar do|kari do|kari de|kar|moklo|mokalo|કરી દો|કરી દે|કરો|કર|મોકલો)\s*(?:\bke\b|કે)\s+(?P<text>.+)",
    # Hindi: "<name> ko msg karo ki <text>"
    rf"(?P<name>.+?)\s*(?:\bko\b|को)\s*{MSG}\s*(?:karo|kar do|bhejo|bhej do|करो|कर दो|भेजो|भेज दो)\s*(?:\bki\b|\bke\b|कि|की)\s+(?P<text>.+)",
    # English: "send a message to <name> that <text>"
    rf"(?:send\s+)?(?:a\s+)?(?:{APP}\s+)?{MSG}\s+(?:to\s+)?(?P<name>.+?)\s+(?:that|saying)\s+(?P<text>.+)",
]
OPEN = rf"^\s*{APP}\s*(?:open|ઓપન|ખોલ(?:ી)?|khol(?:i)?)\s*(?:kari\s*ne|karine|કરીને|ne|ને)?\s*"
LEAD = rf"^\s*(?:(?:hey\s+)?(?:penther|panther|પેન્થર)[\s,]+)?(?:{APP}\s*(?:par|pe|ma|per|પર|પે|માં|पर|पे|में)?\s*)?"


def parse(command):
    """Return (contact, message), or None if this is not a message command."""
    s = re.sub(OPEN, "", command.strip(), flags=re.I)
    s = re.sub(LEAD, "", s, flags=re.I)
    s = re.sub(r"^(?:માં|પર)\s*", "", s)
    for p in PATTERNS:
        m = re.match(p, s, flags=re.I | re.S)
        if m:
            name = re.sub(rf"\s+(?:on\s+)?{APP}$", "", m["name"].strip(), flags=re.I)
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
    """True when WhatsApp Desktop is installed."""
    try:
        import winreg
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "whatsapp"))
        return True
    except (ImportError, OSError):
        return False


def open_web():
    """Reuse the WhatsApp Web tab in Chrome; open a new one only if none is found."""
    import pyautogui, pygetwindow
    chrome = [x for x in pygetwindow.getAllWindows() if "Google Chrome" in x.title]
    if chrome:
        if chrome[0].isMinimized:
            chrome[0].restore()
        chrome[0].activate()
        time.sleep(0.6)
        if not _focused():
            pyautogui.hotkey("ctrl", "shift", "a")  # Chrome tab search
            time.sleep(0.8)
            pyautogui.write("web.whatsapp", interval=0.03)
            time.sleep(0.8)
            pyautogui.press("enter")
            time.sleep(1.0)
            if not _focused():
                pyautogui.press("esc")
        if _focused():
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
    if phone:
        digits = re.sub(r"\D", "", phone)
        webbrowser.open(f"https://web.whatsapp.com/send?phone={digits}&text={urllib.parse.quote(text)}")
        _wait_for_whatsapp(30)
        time.sleep(8)
        if not verify_chat_open(saved, phone=phone):
            raise RuntimeError(f"WhatsApp Web ma '{saved}' ni chat header verify na thai, etle mokalyu nathi.")
    else:
        open_web()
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
