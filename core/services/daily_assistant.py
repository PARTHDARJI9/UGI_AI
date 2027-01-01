"""
PENTHER Daily Assistant — Real Weather (wttr.in), News (Google News RSS),
Morning Brief, Custom Routines, and Safe PC Care (psutil + confirmed temp clean).
"""

from __future__ import annotations

import json
import os
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

import psutil

from memory.db_manager import db
from ui.penther_pc.services import PersistenceService


def get_weather(city: str | None = None) -> str:
    target = (city or db.get_preference("user_city") or "Ahmedabad").strip()
    url = f"https://wttr.in/{urllib.parse.quote(target)}?format=j1"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PENTHER-PC/1.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cur = data["current_condition"][0]
        temp_c = cur.get("temp_C", "?")
        desc = cur.get("weatherDesc", [{}])[0].get("value", "")
        hum = cur.get("humidity", "?")
        return f"{target} ma hal {temp_c}°C ({desc}), humidity {hum}% chhe."
    except Exception as exc:
        return f"{target} nu live weather mali shakyu nahi ({exc})."


def get_news(limit: int = 3) -> list[str]:
    url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PENTHER-PC/1.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        titles = []
        for item in root.findall(".//item/title"):
            if item.text:
                titles.append(item.text.strip())
            if len(titles) >= limit:
                break
        return titles
    except Exception:
        return []


def morning_brief() -> str:
    name = db.get_preference("user_name") or "Parth"
    now = datetime.now().strftime("%A, %d %B %Y, %I:%M %p")
    weather = get_weather()
    news = get_news(limit=3)
    store = PersistenceService()
    pending = [
        t.get("text", str(t)) if isinstance(t, dict) else str(t)
        for t in store.state.get("tasks", [])
        if not (isinstance(t, dict) and t.get("done"))
    ]
    parts = [f"Suprabhat {name}! Aaje {now} chhe.", weather]
    if pending:
        parts.append(f"Tamara {len(pending)} pending tasks chhe: " + ", ".join(pending[:3]) + ".")
    else:
        parts.append("Haju koi pending task nathi.")
    try:
        rems = db.get_pending_reminders() or []
        if rems:
            rem_txt = ", ".join(f"{r['task']} ({r['run_date'][11:16]})" for r in rems[:3])
            parts.append(f"Pending reminders: {rem_txt}.")
    except Exception:
        pass
    if news:
        parts.append("Top news: " + " | ".join(news))
    return "\n".join(parts)


def pc_care_status() -> str:
    cpu = int(round(psutil.cpu_percent(interval=0.2)))
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(os.path.splitdrive(os.getcwd())[0] or "C:\\")
    top_procs = sorted(
        psutil.process_iter(["name", "memory_percent"]),
        key=lambda p: p.info.get("memory_percent") or 0.0,
        reverse=True,
    )[:3]
    top_str = ", ".join(
        f"{p.info.get('name', '?')} ({(p.info.get('memory_percent') or 0.0):.1f}%)" for p in top_procs
    )
    return (
        f"PC Health: CPU {cpu}%, RAM {int(vm.percent)}% ({vm.used / (1024**3):.1f}/{vm.total / (1024**3):.1f} GB), "
        f"Disk free {disk.free / (1024**3):.1f} GB. Top RAM apps: {top_str}."
    )


def clean_temp_files() -> str:
    tdir = tempfile.gettempdir()
    removed = 0
    freed_bytes = 0
    for entry in os.scandir(tdir):
        if entry.is_file():
            try:
                sz = entry.stat().st_size
                os.remove(entry.path)
                removed += 1
                freed_bytes += sz
            except Exception:
                pass
    return f"Temp folder clean kari didhu chhu: {removed} files ({freed_bytes / (1024**2):.1f} MB) free thaya."


def save_routine(name: str, steps_csv: str) -> str:
    store = PersistenceService()
    routines = store.state.setdefault("routines", {})
    steps = [s.strip() for s in steps_csv.split(",") if s.strip()]
    routines[name.lower().strip()] = steps
    store.save()
    return f"Routine '{name}' save kari didhi chhu ({len(steps)} steps)."


def get_routine_steps(name: str) -> list[str] | None:
    store = PersistenceService()
    routines = store.state.get("routines", {})
    return routines.get(name.lower().strip())


def close_pc_app(app_name: str) -> tuple[bool, str]:
    """Gracefully close matching open application windows (whole-name match, verified closed)."""
    import re
    import time

    q = (app_name or "").strip().lower()
    if len(q) < 2:
        return False, "Kayu app bandh karvu chhe e aakhu naam lakho."
    aliases = {
        "chrome": "google chrome",
        "vscode": "visual studio code",
        "code": "visual studio code",
        "calc": "calculator",
        "edge": "microsoft edge",
    }
    target = aliases.get(q, q)
    pat_t = re.compile(rf"(?<![a-z0-9]){re.escape(target)}(?![a-z0-9])")
    pat_q = re.compile(rf"(?<![a-z0-9]){re.escape(q)}(?![a-z0-9])")

    def _find_matches(wins):
        return [
            w for w in wins
            if (w.title or "").strip() and (pat_t.search(w.title.lower()) or pat_q.search(w.title.lower()))
        ]

    try:
        import pygetwindow
        matches = _find_matches(pygetwindow.getAllWindows())
        if not matches:
            return False, f"'{app_name}' ni koi open window mali nathi."
        closed_req = 0
        for w in matches:
            try:
                w.close()
                closed_req += 1
            except Exception:
                pass
        if closed_req == 0:
            return False, f"'{app_name}' close na thayu."
        time.sleep(0.35)
        still_open = _find_matches(pygetwindow.getAllWindows())
        if still_open:
            return False, f"'{app_name}' haju khullu chhe (save dialog hoy to check karo)."
        return True, f"'{app_name}' bandh kari didhu chhu."
    except Exception as exc:
        return False, f"App close karva ma error aavi: {exc}"


def set_pc_brightness(delta: int | None = None, level: int | None = None) -> tuple[bool, str]:
    """Adjust screen brightness if supported by Windows/monitor; otherwise report honestly."""
    try:
        import screen_brightness_control as sbc
        if level is not None:
            target = max(0, min(100, int(level)))
            sbc.set_brightness(target)
            return True, f"Screen brightness {target}% set kari didhi chhu."
        cur_list = sbc.get_brightness()
        cur = int(cur_list[0]) if isinstance(cur_list, list) and cur_list else int(cur_list)
        target = max(0, min(100, cur + (delta or 0)))
        sbc.set_brightness(target)
        return True, f"Screen brightness {target}% kari didhi chhu."
    except Exception:
        return False, "Aa PC/monitor brightness control support kartu nathi (athva driver available nathi)."


def search_pc_files(query: str, max_results: int = 5) -> list[str]:
    """Search local user folders (Desktop, Documents, Downloads, workspace) for matching files."""
    q = (query or "").strip().lower()
    if not q:
        return []
    home = os.path.expanduser("~")
    roots = [
        os.path.join(home, "Desktop"),
        os.path.join(home, "Documents"),
        os.path.join(home, "Downloads"),
        os.getcwd(),
    ]
    found: list[str] = []
    seen: set[str] = set()
    for r in roots:
        if not os.path.isdir(r):
            continue
        r_depth = r.rstrip("\\/").count(os.sep)
        for cur_root, dirs, files in os.walk(r):
            dirs[:] = [d for d in dirs if d not in (".git", "venv", "__pycache__", "node_modules")]
            if cur_root.rstrip("\\/").count(os.sep) - r_depth >= 3:
                dirs[:] = []
            for fn in files:
                if q in fn.lower():
                    full = os.path.join(cur_root, fn)
                    if full not in seen:
                        seen.add(full)
                        found.append(full)
                        if len(found) >= max_results:
                            return found


def parse_reminder_time(text: str, now: datetime | None = None) -> tuple[str, str]:
    """Parse natural time ('at 5 pm', '9 vage', 'in 10 minutes') into (clean_task, YYYY-MM-DD HH:MM:SS)."""
    import re
    from datetime import timedelta

    cur = now or datetime.now()
    raw = (text or "").strip()
    target_dt = cur + timedelta(hours=1)
    clean_task = raw

    m_rel = re.search(r"\b(?:in\s+)?(\d{1,3})\s*(?:min|mins|minute|minutes|minit|મિનિટ)(?:\s+(?:pachi|ma|પછી))?\b", raw, re.I)
    if m_rel:
        mins = int(m_rel.group(1))
        target_dt = cur + timedelta(minutes=mins)
        clean_task = (raw[:m_rel.start()] + " " + raw[m_rel.end():]).strip(" ,.-")
        return (clean_task or raw), target_dt.strftime("%Y-%m-%d %H:%M:%S")

    m_abs = re.search(r"\b(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm|vage|વાગે|વાગ્યે)?\b", raw, re.I)
    if m_abs and (m_abs.group(2) is not None or m_abs.group(3) is not None or "at " in m_abs.group(0).lower()):
        hr = int(m_abs.group(1))
        mn = int(m_abs.group(2) or 0)
        suf = (m_abs.group(3) or "").lower()
        if suf == "pm" and hr < 12:
            hr += 12
        elif suf == "am" and hr == 12:
            hr = 0
        elif suf in ("vage", "વાગે", "વાગ્યે") and 1 <= hr <= 7:
            hr += 12
        hr = max(0, min(23, hr))
        mn = max(0, min(59, mn))
        cand = cur.replace(hour=hr, minute=mn, second=0, microsecond=0)
        if cand <= cur:
            cand += timedelta(days=1)
        target_dt = cand
        clean_task = (raw[:m_abs.start()] + " " + raw[m_abs.end():]).strip(" ,.-")

    return (clean_task or raw), target_dt.strftime("%Y-%m-%d %H:%M:%S")


def check_due_reminders(now: datetime | None = None) -> list[dict]:
    """Return and mark completed any pending reminders whose run_date <= now."""
    cur_str = (now or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    due: list[dict] = []
    for rem in db.get_pending_reminders() or []:
        if (rem.get("run_date") or "") <= cur_str:
            db.mark_reminder_completed(rem["id"])
            due.append(rem)
    return due


def is_windows_autostart_enabled() -> bool:
    if os.name != "nt":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ) as k:
            winreg.QueryValueEx(k, "PENTHER_PC")
            return True
    except OSError:
        return False


def set_windows_autostart(enable: bool) -> tuple[bool, str]:
    """Enable or disable PENTHER starting automatically with Windows."""
    if os.name != "nt":
        return False, "Windows autostart fakt Windows par j chale."
    import sys
    try:
        import winreg
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as k:
            if enable:
                app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ui", "penther_pc_app.py"))
                cmd = f'"{sys.executable}" "{app_path}"'
                winreg.SetValueEx(k, "PENTHER_PC", 0, winreg.REG_SZ, cmd)
                return True, "Windows sathe PENTHER autostart chalu kari didhu chhu."
            try:
                winreg.DeleteValue(k, "PENTHER_PC")
            except FileNotFoundError:
                pass
            return True, "Windows autostart bandh kari didhu chhu."
    except Exception as exc:
        return False, f"Autostart update na thayu: {exc}"
    return found


def parse_reminder_time(text: str, now: datetime | None = None) -> tuple[str, str]:
    """Parse natural time ('at 5 pm', '9 vage', 'in 10 minutes') into (clean_task, YYYY-MM-DD HH:MM:SS)."""
    import re
    from datetime import timedelta

    cur = now or datetime.now()
    raw = (text or "").strip()
    target_dt = cur + timedelta(hours=1)
    clean_task = raw

    m_rel = re.search(r"\b(?:in\s+)?(\d{1,3})\s*(?:min|mins|minute|minutes|minit|મિનિટ)(?:\s+(?:pachi|ma|પછી))?\b", raw, re.I)
    if m_rel:
        mins = int(m_rel.group(1))
        target_dt = cur + timedelta(minutes=mins)
        clean_task = (raw[:m_rel.start()] + " " + raw[m_rel.end():]).strip(" ,.-")
        return (clean_task or raw), target_dt.strftime("%Y-%m-%d %H:%M:%S")

    m_abs = re.search(r"\b(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm|vage|વાગે|વાગ્યે)?\b", raw, re.I)
    if m_abs and (m_abs.group(2) is not None or m_abs.group(3) is not None or "at " in m_abs.group(0).lower()):
        hr = int(m_abs.group(1))
        mn = int(m_abs.group(2) or 0)
        suf = (m_abs.group(3) or "").lower()
        if suf == "pm" and hr < 12:
            hr += 12
        elif suf == "am" and hr == 12:
            hr = 0
        elif suf in ("vage", "વાગે", "વાગ્યે") and 1 <= hr <= 7:
            hr += 12
        hr = max(0, min(23, hr))
        mn = max(0, min(59, mn))
        cand = cur.replace(hour=hr, minute=mn, second=0, microsecond=0)
        if cand <= cur:
            cand += timedelta(days=1)
        target_dt = cand
        clean_task = (raw[:m_abs.start()] + " " + raw[m_abs.end():]).strip(" ,.-")

    return (clean_task or raw), target_dt.strftime("%Y-%m-%d %H:%M:%S")


def check_due_reminders(now: datetime | None = None) -> list[dict]:
    """Return and mark completed any pending reminders whose run_date <= now."""
    cur_str = (now or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    due: list[dict] = []
    for rem in db.get_pending_reminders() or []:
        if (rem.get("run_date") or "") <= cur_str:
            db.mark_reminder_completed(rem["id"])
            due.append(rem)
    return due


def is_windows_autostart_enabled() -> bool:
    if os.name != "nt":
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ) as k:
            winreg.QueryValueEx(k, "PENTHER_PC")
            return True
    except OSError:
        return False


def set_windows_autostart(enable: bool) -> tuple[bool, str]:
    """Enable or disable PENTHER starting automatically with Windows."""
    if os.name != "nt":
        return False, "Windows autostart fakt Windows par j chale."
    import sys
    try:
        import winreg
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as k:
            if enable:
                app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "ui", "penther_pc_app.py"))
                cmd = f'"{sys.executable}" "{app_path}"'
                winreg.SetValueEx(k, "PENTHER_PC", 0, winreg.REG_SZ, cmd)
                return True, "Windows sathe PENTHER autostart chalu kari didhu chhu."
            try:
                winreg.DeleteValue(k, "PENTHER_PC")
            except FileNotFoundError:
                pass
            return True, "Windows autostart bandh kari didhu chhu."
    except Exception as exc:
        return False, f"Autostart update na thayu: {exc}"
