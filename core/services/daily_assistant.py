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
        parts.append(f"Tamara {len(pending)} pending reminders chhe: " + ", ".join(pending[:3]) + ".")
    else:
        parts.append("Haju koi pending reminder nathi.")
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
    return found
