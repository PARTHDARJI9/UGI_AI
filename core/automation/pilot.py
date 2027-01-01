"""
PENTHER Pilot Mode — Windows UIAutomation cursor/keyboard automation
with Esc / mouse-move emergency stop and sensitive-action guard.
"""

from __future__ import annotations

import asyncio
import ctypes
import json
import re
import subprocess
import time
from typing import Any


_user32 = getattr(ctypes, "windll", None) and ctypes.windll.user32


class PilotAborted(RuntimeError):
    """Raised when the user presses Esc or moves the mouse to stop Pilot."""


class PilotEngine:
    SENSITIVE_WORDS = ("send", "post", "submit", "delete", "remove", "pay", "buy", "purchase", "confirm")

    def __init__(self):
        self._stop_requested = False
        self._last_cursor: tuple[int, int] | None = None

    def stop(self):
        self._stop_requested = True

    def reset(self):
        self._stop_requested = False
        self._last_cursor = None

    def check_emergency_stop(self):
        if self._stop_requested:
            raise PilotAborted("Pilot Mode user dwara stop kari didhu chhu.")
        if _user32:
            # VK_ESCAPE = 0x1B; high bit (0x8000) means currently pressed
            if _user32.GetAsyncKeyState(0x1B) & 0x8000:
                self._stop_requested = True
                raise PilotAborted("Esc dabavta Pilot Mode turant stop kari didhu chhu.")
            if self._last_cursor is not None:
                import pyautogui
                cur = pyautogui.position()
                dx = abs(cur[0] - self._last_cursor[0])
                dy = abs(cur[1] - self._last_cursor[1])
                if dx > 140 or dy > 140:
                    self._stop_requested = True
                    raise PilotAborted("Mouse halavta Pilot Mode turant stop kari didhu chhu.")

    @staticmethod
    def inspect_active_window(limit: int = 40) -> list[dict[str, Any]]:
        """Read clickable/editable UI elements + center coordinates from the active window."""
        ps = r"""
Add-Type -AssemblyName UIAutomationClient
$root = [System.Windows.Automation.AutomationElement]::FocusedElement
while ($root -ne $null) {
    $p = [System.Windows.Automation.TreeWalker]::ControlViewWalker.GetParent($root)
    if ($p -eq $null -or $p.Current.ClassName -eq '#32769') { break }
    $root = $p
}
if ($root -eq $null) { exit 0 }
$els = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
$out = @()
foreach ($e in $els) {
    if ($out.Count -ge %d) { break }
    try {
        $ct = $e.Current.ControlType.ProgrammaticName -replace 'ControlType\.', ''
        if ($ct -notin @('Button','Edit','MenuItem','TabItem','Hyperlink','ListItem','CheckBox','ComboBox')) { continue }
        $name = ($e.Current.Name -replace '\s+', ' ').Trim()
        if (-not $name -and $ct -ne 'Edit') { continue }
        $r = $e.Current.BoundingRectangle
        if ($r.Width -le 0 -or $r.Height -le 0) { continue }
        $cx = [int]($r.X + $r.Width / 2)
        $cy = [int]($r.Y + $r.Height / 2)
        $isPwd = [bool]$e.Current.IsPassword
        $out += [PSCustomObject]@{ type=$ct; name=$name; x=$cx; y=$cy; password=$isPwd }
    } catch {}
}
$out | ConvertTo-Json -Compress
""" % int(limit)
        try:
            res = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps],
                capture_output=True,
                text=True,
                timeout=6,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            raw = (res.stdout or "").strip()
            if not raw:
                return []
            data = json.loads(raw)
            return data if isinstance(data, list) else [data]
        except Exception:
            return []

    def click_element(self, label: str, elements: list[dict[str, Any]] | None = None, confirmed: bool = False) -> str:
        self.check_emergency_stop()
        els = elements if elements is not None else self.inspect_active_window()
        q = (label or "").strip().lower()
        match = next((e for e in els if q and q in (e.get("name") or "").lower()), None)
        if not match:
            raise RuntimeError(f"Screen par '{label}' button/element malyo nahi.")
        if not confirmed and any(w in (match.get("name") or "").lower() for w in self.SENSITIVE_WORDS):
            return f"Pilot '{match['name']}' par click karva mange chhe. Aa sensitive action chhe — ha/na kaho."
        import pyautogui
        x, y = int(match["x"]), int(match["y"])
        pyautogui.moveTo(x, y, duration=0.18)
        pyautogui.click(x, y)
        self._last_cursor = pyautogui.position()
        return f"'{match['name']}' par click kari didhu chhu."

    def type_text(self, text: str, elements: list[dict[str, Any]] | None = None) -> str:
        self.check_emergency_stop()
        els = elements if elements is not None else self.inspect_active_window()
        if any(e.get("password") for e in els):
            raise RuntimeError("Password box detect thayo chhe — suraksha mate Pilot typing nahi kare.")
        import pyautogui
        import pyperclip
        pyperclip.copy(text)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.15)
        return f"'{text}' type kari didhu chhu."

    def run_task(self, goal: str, router=None, max_steps: int = 5) -> str:
        self.reset()
        clean_goal = re.sub(r"^(?:pilot\s+mode|pilot)\s*[:\-]?\s*", "", (goal or "").strip(), flags=re.I)
        if not clean_goal:
            return "Pilot Mode mate su kaam karvu chhe e batavo."

        # Fast deterministic Pilot commands
        m_click = re.match(r"^click\s+(?:on\s+)?(.+)$", clean_goal, re.I)
        if m_click:
            try:
                return self.click_element(m_click.group(1))
            except (PilotAborted, RuntimeError) as exc:
                return str(exc)

        m_type = re.match(r"^type\s+(.+)$", clean_goal, re.I)
        if m_type:
            try:
                return self.type_text(m_type.group(1))
            except (PilotAborted, RuntimeError) as exc:
                return str(exc)

        if router is None:
            return "Pilot AI planner mate router upalabdh nathi."

        history: list[str] = []
        try:
            for step in range(max_steps):
                self.check_emergency_stop()
                els = self.inspect_active_window()
                if not els:
                    return "Active window na UI buttons read na thai shakya."
                summary = [{"type": e["type"], "name": e["name"]} for e in els[:30]]
                prompt = (
                    f"Goal: {clean_goal}\n"
                    f"Completed steps: {history}\n"
                    f"Visible UI elements: {json.dumps(summary, ensure_ascii=False)}\n"
                    'Return ONLY JSON for next action: {"action":"click"|"type"|"press"|"done","target":"element name","text":"text or key"}'
                )
                raw = asyncio.run(router.generate(prompt, complexity="fast"))
                m = re.search(r"\{.*\}", raw or "", re.S)
                if not m:
                    return f"Pilot plan samji na shakyo: {raw[:120]}"
                plan = json.loads(m.group(0))
                act = (plan.get("action") or "").lower()
                target = (plan.get("target") or "").strip()
                txt = (plan.get("text") or "").strip()

                if act == "done":
                    return txt or ("; ".join(history) if history else "Pilot kaam puru kari didhu chhu.")
                if act == "click":
                    if any(w in target.lower() for w in self.SENSITIVE_WORDS):
                        return f"Pilot '{target}' par click karva mange chhe. Aa sensitive action chhe — ha/na kaho."
                    history.append(self.click_element(target, els))
                elif act == "type":
                    history.append(self.type_text(txt, els))
                elif act == "press":
                    import pyautogui
                    self.check_emergency_stop()
                    pyautogui.press(txt or "enter")
                    history.append(f"'{txt or 'enter'}' key dabavi.")
                else:
                    return f"Pilot unknown action: {act}"
                time.sleep(0.4)
            return "Pilot steps complete: " + "; ".join(history)
        except (PilotAborted, RuntimeError) as exc:
            return str(exc)
        except Exception as exc:
            return f"Pilot error: {exc}"


pilot_engine = PilotEngine()
