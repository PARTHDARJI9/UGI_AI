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


def ensure_desktop_tools_registered():
    global _REGISTERED
    if _REGISTERED:
        return
    tool_manager.register_tool("open_app", _open_app, "Open a Windows PC application or website", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("whatsapp_chat", _whatsapp_chat, "Open a WhatsApp contact chat and optionally send a message", "COMMUNICATION", RiskLevel.LOW)
    tool_manager.register_tool("screenshot", _screenshot, "Take a desktop screenshot", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("volume_up", _volume_up, "Increase system volume", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("volume_down", _volume_down, "Decrease system volume", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("mute", _mute, "Mute or unmute system audio", "SYSTEM", RiskLevel.LOW)
    tool_manager.register_tool("web_search", _web_search, "Search Google in browser", "WEB", RiskLevel.LOW)
    _REGISTERED = True
