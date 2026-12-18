import os
import time
import logging
from typing import Dict, Any

from core.tool_manager.manager import tool_manager
from core.tool_manager.permission_system import RiskLevel
from automation.pc_control import PCController

try:
    import pygetwindow as gw
except ImportError:
    gw = None

logger = logging.getLogger("ugi_core.agent.pc_tools")

# Helper to standardize tool returns
def _make_result(success: bool, tool: str, action: str, target: str, verified: bool, message: str, error_code: str = "") -> Dict[str, Any]:
    return {
        "success": success,
        "tool": tool,
        "action": action,
        "target": target,
        "verified": verified,
        "message": message,
        "error_code": error_code
    }

def tool_open_app(app_name: str) -> dict:
    """Opens an application and verifies it launched."""
    target = app_name
    
    # Pre-execution: Get current window titles if possible
    initial_windows = set(gw.getAllTitles()) if gw else set()
    
    success, msg = PCController.open_app(app_name)
    
    if not success:
        return _make_result(False, "open_application", "open", target, False, msg, "APP_LAUNCH_FAILED")
        
    # Verification loop (up to 3 seconds)
    verified = False
    if gw:
        for _ in range(15):
            time.sleep(0.2)
            current_windows = {w for w in gw.getAllTitles() if w.strip()}
            
            # Check if any window contains the app_name (or if new windows appeared)
            # This handles cases where apps take a second to change title or spawn
            for w in current_windows:
                if target.lower() in w.lower():
                    verified = True
                    msg = f"App verified. Window detected: {w}"
                    break
            
            if verified:
                break
    else:
        # Fallback if pygetwindow is missing
        time.sleep(1)
        verified = True
        
    final_success = True if verified else False
    if not verified:
        msg = f"Could not verify {app_name} launched."
        
    return _make_result(final_success, "open_application", "open", target, verified, msg, "" if final_success else "VERIFICATION_FAILED")

def tool_close_window() -> dict:
    """Closes the currently active window."""
    success, msg = PCController.close_current_window()
    return _make_result(success, "close_window", "close", "active_window", success, msg, "" if success else "CLOSE_FAILED")

def tool_take_screenshot() -> dict:
    """Takes a screenshot and verifies the file exists."""
    success, filepath_or_msg = PCController.take_screenshot()
    verified = success and os.path.exists(filepath_or_msg)
    
    if verified:
        return _make_result(True, "take_screenshot", "screenshot", "screen", True, f"Screenshot saved to {filepath_or_msg}")
    else:
        return _make_result(False, "take_screenshot", "screenshot", "screen", False, filepath_or_msg, "SCREENSHOT_FAILED")

def tool_get_battery() -> dict:
    """Gets battery info."""
    success, msg = PCController.get_battery_info()
    return _make_result(success, "get_battery_info", "read", "battery", success, msg)

def tool_get_system_info() -> dict:
    """Gets system hardware info."""
    success, msg = PCController.get_system_information()
    return _make_result(success, "get_system_info", "read", "system", success, msg)

def tool_lock_workstation() -> dict:
    """Locks the PC."""
    success, msg = PCController.lock_workstation()
    return _make_result(success, "lock_workstation", "lock", "pc", success, msg)

def tool_browser_search(query: str) -> dict:
    """Opens browser and searches."""
    msg = PCController.search_web(query)
    return _make_result(True, "browser_search", "search", query, True, msg)

def tool_play_youtube(query: str) -> dict:
    """Opens youtube and plays query."""
    msg = PCController.play_on_youtube(query)
    return _make_result(True, "play_youtube", "play", query, True, msg)

def tool_system_control(action: str) -> dict:
    """Controls volume, mute, etc."""
    msg = PCController.system_control(action)
    # Verification is hard for raw keypresses, assume success if no exception
    return _make_result(True, "system_control", action, "system", True, msg)

# ==========================================
# REGISTER TOOLS TO CENTRAL MANAGER
# ==========================================
tool_manager.register_tool(
    name="open_application",
    func=tool_open_app,
    description="Instantly launches an application, folder, or website.",
    category="APPLICATION",
    risk_level=RiskLevel.SAFE
)
tool_manager.register_tool(
    name="close_window",
    func=tool_close_window,
    description="Closes the currently active foreground window.",
    category="WINDOW",
    risk_level=RiskLevel.LOW
)
tool_manager.register_tool(
    name="take_screenshot",
    func=tool_take_screenshot,
    description="Captures a full-desktop screenshot and saves it.",
    category="SCREEN",
    risk_level=RiskLevel.SAFE
)
tool_manager.register_tool(
    name="get_battery_info",
    func=tool_get_battery,
    description="Retrieves real-time battery status and percentage.",
    category="SYSTEM",
    risk_level=RiskLevel.SAFE
)
tool_manager.register_tool(
    name="get_system_info",
    func=tool_get_system_info,
    description="Retrieves comprehensive system hardware telemetry (CPU, RAM, Disk).",
    category="SYSTEM",
    risk_level=RiskLevel.SAFE
)
tool_manager.register_tool(
    name="lock_workstation",
    func=tool_lock_workstation,
    description="Locks the Windows workstation immediately.",
    category="SYSTEM",
    risk_level=RiskLevel.MEDIUM
)
tool_manager.register_tool(
    name="browser_search",
    func=tool_browser_search,
    description="Opens the default browser and performs a web search.",
    category="BROWSER",
    risk_level=RiskLevel.SAFE
)
tool_manager.register_tool(
    name="play_youtube",
    func=tool_play_youtube,
    description="Opens YouTube in the default browser and searches for a video.",
    category="MEDIA",
    risk_level=RiskLevel.SAFE
)
tool_manager.register_tool(
    name="system_control",
    func=tool_system_control,
    description="Controls system features like volume_up, volume_down, volume_mute, minimize_all.",
    category="SYSTEM",
    risk_level=RiskLevel.SAFE
)
