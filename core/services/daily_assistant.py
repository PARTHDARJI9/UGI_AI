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
