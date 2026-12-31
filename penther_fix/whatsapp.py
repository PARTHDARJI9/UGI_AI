"""WhatsApp command for PENTHER (Windows, WhatsApp Desktop).
pip install pyautogui pyperclip pygetwindow
"""
import json, os, re, time, urllib.parse

APP = r"(?:whats\s?app|વો?ટ્સ\s?(?:એ|ઍ)પ|વ્હો?ટ્સ\s?(?:એ|ઍ)પ|व्हाट्स\s?(?:ए|ऐ)प|वॉट्स\s?(?:ए|ऐ)प)"
MSG = r"(?:msg|message|massage|mesej|મેસેજ|मैसेज|मेसेज|संदेश)"
PATTERNS = [
    # Gujarati / romanised: "<name> ne msg karo ke <text>"
    rf"(?P<name>.+?)\s*(?:\bne\b|ને)\s*{MSG}\s*(?:karo|kar do|kari do|kari de|kar|moklo|mokalo|કરી દો|કરી દે|કરો|કર|મોકલો)\s*(?:\bke\b|કે)\s+(?P<text>.+)",
    # Hindi: "<name> ko msg karo ki <text>"
    rf"(?P<name>.+?)\s*(?:\bko\b|को)\s*{MSG}\s*(?:karo|kar do|bhejo|bhej do|करो|कर दो|भेजो|भेज दो)\s*(?:\bki\b|\bke\b|कि|की)\s+(?P<text>.+)",
    # English: "send a message to <name> that <text>"
    rf"(?:send\s+)?(?:a\s+)?(?:{APP}\s+)?{MSG}\s+(?:to\s+)?(?P<name>.+?)\s+(?:that|saying)\s+(?P<text>.+)",
]
LEAD = rf"^\s*(?:(?:hey\s+)?(?:penther|panther|પેન્થર)[\s,]+)?(?:{APP}\s*(?:par|pe|ma|per|પર|પે|માં|पर|पे|में)?\s*)?"


def parse(command):
    """Return (contact, message), or None if this is not a message command."""
    s = re.sub(LEAD, "", command.strip(), flags=re.I)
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
            for c in json.load(f):
                if name.casefold() in [a.casefold() for a in [c["name"], *c.get("aliases", [])]]:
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


def prepare(name, text):
    """Open the chat and type the message WITHOUT sending it."""
    import pyautogui
    saved, phone = lookup(name)
    if phone:                     # most reliable: opens that exact chat
        digits = re.sub(r"\D", "", phone)
        os.startfile(f"whatsapp://send?phone={digits}&text={urllib.parse.quote(text)}")
        _wait_for_whatsapp()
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
        _paste(text)
    return saved


def send():
    """Call only after the user says yes."""
    import pyautogui
    if not _focused():
        raise RuntimeError("WhatsApp saame nathi, message mokalyo nahi")
    pyautogui.press("enter")
