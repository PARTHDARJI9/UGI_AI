"""
Registers desktop & WhatsApp tools into core.tool_manager.manager.tool_manager
so the unified core pipeline executes all actions through ToolRegistry.
"""

from __future__ import annotations

import urllib.parse
import webbrowser

from core.tool_manager.manager import tool_manager
from core.tool_manager.permission_system import RiskLevel

_REGISTERED = False


def _open_app(app_name: str = "", **kwargs) -> str:
    from ui.penther_pc.services import WindowsControlService
    target = (
        app_name
        or kwargs.get("object")
        or kwargs.get("target")
        or kwargs.get("name")
        or kwargs.get("app")
        or ""
    )
    return WindowsControlService.launch_pc_app(str(target))


def _whatsapp_chat(contact_name: str = "", message_text: str = "", confirmed: bool = False, **_kwargs) -> str:
    from ui.penther_pc import whatsapp as wa
    try:
        saved = wa.prepare(contact_name, message_text)
        if confirmed:
            wa.send(saved)
            return f"{saved} ne message mokli didho chhe."
        return f"{saved} ne message lakhyo chhe. Mokalu?"
    except RuntimeError as exc:
        return str(exc)


def _screenshot(**_kwargs) -> str:
    from ui.penther_pc.services import WindowsControlService
    path = WindowsControlService.take_screenshot()
    return f"Screenshot saved: {path}"


def _volume_up(**_kwargs) -> str:
    from ui.penther_pc.services import WindowsControlService
    WindowsControlService.send_media_key(0xAF)
    return "Volume increased."


def _volume_down(**_kwargs) -> str:
    from ui.penther_pc.services import WindowsControlService
    WindowsControlService.send_media_key(0xAE)
    return "Volume decreased."


def _mute(**_kwargs) -> str:
    from ui.penther_pc.services import WindowsControlService
    WindowsControlService.send_media_key(0xAD)
    return "Audio muted/unmuted."


def _web_search(query: str = "", **_kwargs) -> str:
    webbrowser.open(f"https://www.google.com/search?q={urllib.parse.quote(query)}")
    return f"Opened Google search for '{query}'."


def _close_app(app_name: str = "", **_kwargs) -> tuple[bool, str]:
    from core.services.daily_assistant import close_pc_app
    return close_pc_app(str(app_name))


def _whatsapp_open(profile_hint: str = "", **_kwargs) -> str:
    from ui.penther_pc import whatsapp as wa
    _, msg = wa.open_whatsapp_smart(profile_hint=str(profile_hint or ""))
    return msg


def _read_unread_whatsapp(**_kwargs) -> str:
    from ui.penther_pc import whatsapp as wa
    status, items = wa.read_unread_chats()
    if status == "ask_profile":
        return items[0] if items else "Kaya Chrome ma WhatsApp kholu?"
    if status == "unreadable":
        return "WhatsApp ni unread chat list vanchi shaki nahi."
    if items:
        return "WhatsApp chat list ma unread chats: " + " | ".join(items)
    return "WhatsApp chat list ma koi unread message dekhayo nathi."


def _youtube_play(query: str = "", **_kwargs) -> str:
    q = str(query or "").strip()
    webbrowser.open(f"https://www.youtube.com/results?search_query={urllib.parse.quote(q)}")
    return f"YouTube par '{q}' kholi didhu chhu."


def _set_brightness(level: int | None = None, delta: int | None = None, **_kwargs) -> tuple[bool, str]:
    from core.services.daily_assistant import set_pc_brightness
    return set_pc_brightness(delta=delta, level=level)


def _add_task(text: str = "", **_kwargs) -> str:
    from ui.penther_pc.services import PersistenceService
    item = str(text or "").strip()
    store = PersistenceService()
    tasks = store.state.setdefault("tasks", [])
    tasks.append({"text": item, "done": False})
    store.save()
    return f"Task add kari didhu chhu: '{item}'."


def _list_tasks(**_kwargs) -> str:
    from ui.penther_pc.services import PersistenceService
    store = PersistenceService()
    pending = [
        t.get("text", str(t)) if isinstance(t, dict) else str(t)
        for t in store.state.get("tasks", [])
        if not (isinstance(t, dict) and t.get("done"))
    ]
    return ("Tamara tasks: " + "; ".join(pending[:8])) if pending else "Tamara koi pending task nathi."


def _add_reminder(text: str = "", **_kwargs) -> str:
    from core.services.daily_assistant import parse_reminder_time
    from memory.db_manager import db
    from ui.penther_pc.services import PersistenceService
    clean_task, run_date = parse_reminder_time(str(text or ""))
    db.save_reminder(clean_task, run_date)
    store = PersistenceService()
    store.state.setdefault("tasks", []).append({"text": clean_task, "when": run_date, "done": False})
    store.save()
    return f"Reminder save kari didhu chhu: '{clean_task}' ({run_date[11:16]})."


def _save_memory(text: str = "", **_kwargs) -> str:
    from memory.db_manager import db
    fact = str(text or "").strip()
    db.save_fact(fact)
    db.save_note(fact[:40], fact)
    return f"Yaad rakhi lidhu chhu: '{fact}'."


def _recall_memory(query: str = "", **_kwargs) -> str:
    from memory.db_manager import db
    q = str(query or "").strip().lower()
    pool = (db.get_all_facts() or []) + [n.get("content", "") for n in (db.get_notes() or [])]
    if q:
        tokens = [t for t in q.split() if len(t) >= 2]
        hits = [f for f in pool if any(t in f.lower() for t in tokens)]
    else:
        hits = pool[:5]
    return ("Tamari saved memory: " + " | ".join(hits[:4])) if hits else "Aa vishay par koi saved memory mali nathi."


def _search_files(query: str = "", **_kwargs) -> str:
    from core.services.daily_assistant import search_pc_files
    hits = search_pc_files(str(query or ""))
    return (f"PC ma {len(hits)} file mali: " + " | ".join(hits)) if hits else f"PC ma '{query}' naam ni koi file mali nathi."


def _get_weather(city: str = "", **_kwargs) -> str:
    from core.services.daily_assistant import get_weather
    return get_weather(str(city or "").strip() or None)


def _get_news(limit: int = 3, **_kwargs) -> str:
    from core.services.daily_assistant import get_news
    items = get_news(limit=int(limit or 3))
    return ("Aaj na top news: " + " | ".join(items)) if items else "Hal live news mali shakya nathi."


def _get_time(**_kwargs) -> str:
    from datetime import datetime
    return f"Haju {datetime.now().strftime('%I:%M %p')}, {datetime.now().strftime('%A, %d %B %Y')} chhe."


def _morning_brief(**_kwargs) -> str:
    from core.services.daily_assistant import morning_brief
    return morning_brief()


def _pc_health(**_kwargs) -> str:
    from core.services.daily_assistant import pc_care_status
    return pc_care_status()


def _lock_pc(**_kwargs) -> tuple[bool, str]:
    return False, "Confirmation required: PC lock karu? (ha/na)"


def _delete_file(path: str = "", **_kwargs) -> tuple[bool, str]:
    return False, f"Confirmation required: '{path}' delete karu? (ha/na)"


def _shutdown_pc(mode: str = "shutdown", **_kwargs) -> tuple[bool, str]:
    return False, f"Confirmation required: PC {mode} karu? (ha/na)"


def ensure_desktop_tools_registered():
    global _REGISTERED
    if _REGISTERED:
        return
    tool_manager.register_tool("open_app", _open_app, "Open a Windows PC application or website", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("close_app", _close_app, "Gracefully close an open PC application window", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("whatsapp_open", _whatsapp_open, "Open WhatsApp Desktop or WhatsApp Web", "COMMUNICATION", RiskLevel.LOW)
    tool_manager.register_tool("read_unread_whatsapp", _read_unread_whatsapp, "Read ONLY unread contact names and counts from WhatsApp chat list (no message text)", "COMMUNICATION", RiskLevel.LOW)
    tool_manager.register_tool("whatsapp_chat", _whatsapp_chat, "Open a WhatsApp contact chat or prepare a message", "COMMUNICATION", RiskLevel.LOW)
    tool_manager.register_tool("youtube_play", _youtube_play, "Search and play a song or video on YouTube", "WEB", RiskLevel.LOW)
    tool_manager.register_tool("web_search", _web_search, "Search Google in browser", "WEB", RiskLevel.LOW)
    tool_manager.register_tool("screenshot", _screenshot, "Take a desktop screenshot", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("volume_up", _volume_up, "Increase system volume", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("volume_down", _volume_down, "Decrease system volume", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("mute", _mute, "Mute or unmute system audio", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("set_brightness", _set_brightness, "Adjust screen brightness level or delta", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("add_task", _add_task, "Add a new task", "PRODUCTIVITY", RiskLevel.LOW)
    tool_manager.register_tool("list_tasks", _list_tasks, "List pending tasks", "PRODUCTIVITY", RiskLevel.LOW)
    tool_manager.register_tool("add_reminder", _add_reminder, "Add a timed reminder", "PRODUCTIVITY", RiskLevel.LOW)
    tool_manager.register_tool("save_memory", _save_memory, "Save a fact or note to long-term memory", "MEMORY", RiskLevel.LOW)
    tool_manager.register_tool("recall_memory", _recall_memory, "Search and recall saved facts or notes", "MEMORY", RiskLevel.LOW)
    tool_manager.register_tool("search_files", _search_files, "Search local PC folders for a file", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("get_weather", _get_weather, "Get live weather for a city", "INFO", RiskLevel.LOW)
    tool_manager.register_tool("get_news", _get_news, "Get today's top news headlines", "INFO", RiskLevel.LOW)
    tool_manager.register_tool("get_time", _get_time, "Get current time and date", "INFO", RiskLevel.LOW)
    tool_manager.register_tool("morning_brief", _morning_brief, "Get morning briefing with weather, tasks, reminders, news", "INFO", RiskLevel.LOW)
    tool_manager.register_tool("pc_health", _pc_health, "Get CPU, RAM, and disk health status", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("lock_pc", _lock_pc, "Lock Windows PC (requires confirmation)", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("delete_file", _delete_file, "Delete a file (requires confirmation)", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("shutdown_pc", _shutdown_pc, "Shutdown or restart PC (requires confirmation)", "SYSTEM", RiskLevel.LOW)
    _REGISTERED = True
