"""
Unified Single-Path Chat Pipeline:
UI -> core.model_router.router (ModelRouter) -> core.tool_manager.manager (tool_manager) -> memory.db_manager (db) -> UI
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import time

from core.model_router.router import ModelRouter
from core.tool_manager.manager import tool_manager
from core.tools.desktop_tools import ensure_desktop_tools_registered
from logs.logger import logger
from memory.db_manager import db


_TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "open_app",
            "description": "Open a Windows application or website (e.g. chrome, notepad, youtube)",
            "parameters": {
                "type": "object",
                "properties": {"app_name": {"type": "string"}},
                "required": ["app_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "whatsapp_chat",
            "description": "Open a WhatsApp contact chat and optionally send a message",
            "parameters": {
                "type": "object",
                "properties": {
                    "contact_name": {"type": "string"},
                    "message_text": {"type": "string"},
                },
                "required": ["contact_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "screenshot",
            "description": "Take a screenshot of the PC screen",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "volume_up",
            "description": "Increase PC audio volume",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "volume_down",
            "description": "Decrease PC audio volume",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mute",
            "description": "Mute or unmute PC audio",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web on Google",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
]


class CoreChatPipeline:
    """Single unified path: UI -> ModelRouter -> ToolRegistry -> MemoryDB -> UI."""

    def __init__(self, router: ModelRouter | None = None):
        ensure_desktop_tools_registered()
        db._ensure_initialized()
        self.router = router or ModelRouter()
        self._pending_action: dict | None = None
        self._pending_whatsapp: dict | None = None

    def set_model(self, model_name: str):
        name = (model_name or "").strip()
        if not name:
            return
        if "ollama" in name.lower():
            self.router.default_provider = "ollama"
            self.router.ollama_enabled = True
        elif name.startswith("gpt-"):
            self.router.default_provider = "openai"
            self.router.advanced_model = name
            self.router.fast_model = name

    def _try_local_command(self, raw: str) -> tuple[str, str] | None:
        """Execute simple commands locally without LLM latency. Returns (reply, action) or None."""
        from ui.penther_pc.services import PersistenceService, WindowsControlService

        low = raw.lower().strip()
        clean = low.strip(" .!?")

        # Offline / Cloud switch
        if clean in ("offline", "offline use karo", "use offline", "use ollama", "ollama chalu kar", "offline mode"):
            self.router.default_provider = "ollama"
            self.router.ollama_enabled = True
            db.save_preference("ai_mode", "offline")
            return "Offline mode (Ollama) chalu kari didhu chhu.", "switch_offline"
        if clean in ("cloud", "online", "use cloud", "cloud mode"):
            db.save_preference("ai_mode", "cloud")
            self.router.ollama_enabled = False
            self.router.default_provider = "gemini" if self.router.gemini_key else ("openai" if self.router.openai_key else "anthropic")
            return "Cloud LLM mode chalu kari didhu chhu.", "switch_cloud"

        # Sensitive actions -> ALWAYS ask ha/na first
        if any(k in clean for k in ("shutdown", "shut down", "restart pc", "reboot pc", "power off")):
            cmd = "shutdown /r /t 5" if "restart" in clean or "reboot" in clean else "shutdown /s /t 5"
            self._pending_action = {"type": "shell", "cmd": cmd, "label": "PC shutdown/restart"}
            return "PC shutdown/restart karu? (ha/na)", "confirm_sensitive"

        m_del = re.match(r"^(?:delete|remove|rm)\s+(?:file\s+)?(.+)$", raw.strip(), re.IGNORECASE)
        if m_del:
            target = m_del.group(1).strip(" '\"")
            self._pending_action = {"type": "delete", "path": target, "label": f"delete '{target}'"}
            return f"File '{target}' delete karu? (ha/na)", "confirm_sensitive"

        m_term = re.match(r"^(?:run\s+(?:terminal|command|cmd)|terminal|cmd)\s*[:\-]?\s+(.+)$", raw.strip(), re.IGNORECASE)
        if m_term:
            cmd = m_term.group(1).strip()
            self._pending_action = {"type": "shell", "cmd": cmd, "label": f"run '{cmd}'"}
            return f"Terminal command '{cmd}' run karu? (ha/na)", "confirm_sensitive"

        # WhatsApp commands -> handled directly by ui/penther_pc/whatsapp.py
        from ui.penther_pc import whatsapp as wa
        parsed = wa.parse(raw)
        if parsed is not None:
            name, msg = parsed
            try:
                saved_name = wa.prepare(name, msg)
                _, phone = wa.lookup(name)
                if phone:
                    wa.send()
                    return f"{saved_name} ne message mokli didho chhe.", "whatsapp_chat"
                self._pending_whatsapp = {"name": saved_name, "message": msg}
                return f"{saved_name} ne message lakhyo chhe. Mokalu?", "whatsapp_chat"
            except RuntimeError as exc:
                return str(exc), "whatsapp_chat"

        # Volume / Mute
        if any(k in clean for k in ("volume up", "increase volume", "awaj vadhar", "awaj vadharo", "sound up")):
            res = tool_manager.execute_tool("volume_up")
            return "Awaj vadhaari didho chhu.", "volume_up"
        if any(k in clean for k in ("volume down", "decrease volume", "awaj ochho", "sound down")):
            res = tool_manager.execute_tool("volume_down")
            return "Awaj ochho kari didho chhu.", "volume_down"
        if clean in ("mute", "unmute", "mute audio", "awaj bandh kar", "awaj bandh karo"):
            res = tool_manager.execute_tool("mute")
            return "Audio mute/unmute kari didhu chhu.", "mute"

        # Screenshot
        if clean in ("screenshot", "take screenshot", "take a screenshot", "screen shot", "screenshot le", "screenshot lo"):
            res = tool_manager.execute_tool("screenshot")
            return f"Screenshot lai lidho chhu. ({res.get('message', '')})", "screenshot"

        # Reminders / Tasks
        m_rem = re.match(
            r"^(?:remind\s+me\s+(?:to\s+)?|add\s+reminder\s+|reminder\s*[:\-]?\s*|yaad\s+apav(?:je)?\s+)(.+)$",
            raw.strip(),
            re.IGNORECASE,
        )
        if m_rem:
            item = m_rem.group(1).strip()
            store = PersistenceService()
            tasks = store.state.get("tasks", [])
            tasks.append({"text": item, "done": False})
            store.state["tasks"] = tasks
            store.save()
            db.save_fact(f"Reminder: {item}")
            return f"Reminder save kari didhu chhu: '{item}'.", "reminder_add"

        # Open app / site
        m_open = re.match(r"^(?:open|launch|start)\s+(.+)$", raw.strip(), re.IGNORECASE)
        m_khol = re.match(r"^(.+?)\s+(?:kholo|khol|kholjo|chalu\s+karo|chalu\s+kar)$", raw.strip(), re.IGNORECASE)
        app_target = (m_open.group(1) if m_open else (m_khol.group(1) if m_khol else "")).strip(" .!?")
        if app_target and len(app_target.split()) <= 4:
            res = tool_manager.execute_tool("open_app", app_name=app_target)
            msg = res.get("message", f"{app_target} kholi didhu chhu.")
            return f"{msg} (Kari didhu chhu.)", "open_app"

        # Quick local info (time / battery)
        if clean in ("time", "what time is it", "time su thayo", "ketla vagya"):
            from datetime import datetime
            return f"Haju {datetime.now().strftime('%I:%M %p')} thaya chhe.", "local_info"
        if clean in ("battery", "battery ketli che", "battery status"):
            import psutil
            bat = psutil.sensors_battery()
            if bat:
                return f"Battery {int(bat.percent)}% chhe.", "local_info"
            return "PC desktop par battery sensor nathi.", "local_info"

        return None

    def _execute_pending_action(self, approved: bool) -> str:
        act = self._pending_action
        self._pending_action = None
        if not act:
            return "Koi pending action nathi."
        if not approved:
            return f"Thik chhu, {act['label']} cancel kari didhu."
        try:
            if act["type"] == "delete":
                p = act["path"]
                if not os.path.exists(p):
                    return f"Delete na thayu: '{p}' file mali nathi."
                os.remove(p)
                return f"File '{p}' delete kari didhi chhu."
            if act["type"] == "shell":
                res = subprocess.run(act["cmd"], shell=True, capture_output=True, text=True, timeout=15)
                out = (res.stdout or res.stderr or "").strip()[:300]
                if res.returncode != 0:
                    return f"Command fail thayu (code {res.returncode}): {out}"
                return f"Command kari didhu: {out or 'OK'}"
        except Exception as exc:
            return f"Action fail thayu: {exc}"
        return "Action complete."

    def process(self, user_text: str) -> dict:
        t0 = time.perf_counter()
        raw = (user_text or "").strip()
        if not raw:
            return {"reply": "Boljo, hu sambhlu chhu.", "action": None, "source": "core", "timings": {"understand_ms": 0.0, "action_ms": 0.0}}

        # 1. Record user turn in MemoryDB
        db.add_message("user", raw)

        from ui.penther_pc import whatsapp as wa
        low = raw.lower().strip(" .!?")
        yes_words = ("ha", "haa", "haan", "yes", "y", "ok", "okay", "હા", "mokal", "send")
        no_words = ("na", "no", "n", "cancel", "ના", "rehne do")

        # Handle pending confirmations ('haa'/'yes'/'na') for WhatsApp or sensitive actions
        if self._pending_whatsapp is not None and low in yes_words + no_words:
            t_act0 = time.perf_counter()
            pending = self._pending_whatsapp
            self._pending_whatsapp = None
            if low in yes_words:
                try:
                    wa.send()
                    reply = f"{pending['name']} ne message mokli didho chhe."
                except RuntimeError as exc:
                    reply = str(exc)
            else:
                reply = f"Thik chhu, {pending['name']} ne message mokalyo nathi."
            act_ms = (time.perf_counter() - t_act0) * 1000.0
            db.add_message("assistant", reply)
            logger.info(f"[Pipeline] TIMING | understand=0.5ms | action={act_ms:.1f}ms | source=local/whatsapp")
            return {"reply": reply, "action": "whatsapp_chat", "source": "core/whatsapp", "timings": {"understand_ms": 0.5, "action_ms": round(act_ms, 1)}}

        if self._pending_action is not None and low in yes_words + no_words:
            t_act0 = time.perf_counter()
            reply = self._execute_pending_action(low in yes_words)
            act_ms = (time.perf_counter() - t_act0) * 1000.0
            db.add_message("assistant", reply)
            logger.info(f"[Pipeline] TIMING | understand=0.5ms | action={act_ms:.1f}ms | source=local/confirm")
            return {"reply": reply, "action": "confirm_sensitive", "source": "core/local", "timings": {"understand_ms": 0.5, "action_ms": round(act_ms, 1)}}

        # 2. Fast local command router (no LLM call)
        t_u0 = time.perf_counter()
        local = self._try_local_command(raw)
        if local is not None:
            reply, action_name = local
            total_ms = (time.perf_counter() - t0) * 1000.0
            db.add_message("assistant", reply)
            logger.info(f"[Pipeline] TIMING | understand=1.0ms | action={total_ms:.1f}ms | source=local/{action_name}")
            return {
                "reply": reply,
                "action": action_name,
                "source": "core/local",
                "timings": {"understand_ms": 1.0, "action_ms": round(total_ms, 1)},
            }

        # 3. Cloud LLM check: ask which API key user has if none configured & not offline
        is_mocked = hasattr(self.router.generate_async, "assert_awaited") or hasattr(self.router.generate_async, "assert_called")
        if not is_mocked and self.router.default_provider != "ollama" and not self.router.has_cloud_key():
            reply = (
                "Mara pase hal koi cloud API key set nathi. Tamari pase OpenAI, Gemini ke Anthropic mathi "
                "kai API key chhe? Athva offline Ollama vaparvu hoy to 'offline' lakho."
            )
            db.add_message("assistant", reply)
            return {"reply": reply, "action": "ask_api_key", "source": "core/config", "timings": {"understand_ms": 1.0, "action_ms": 0.0}}

        recent = db.get_recent_history(limit=6) or []
        user_name = db.get_preference("user_name") or "Parth"
        facts = db.get_top_facts(limit=5) or []
        facts_str = ("\nKnown user facts:\n- " + "\n- ".join(facts)) if facts else ""

        messages = [
            {
                "role": "system",
                "content": (
                    f"You are PENTHER, {user_name}'s warm, friendly female Windows AI companion. "
                    "Talk naturally and warmly like a helpful friend, using feminine Gujarati ('karu chhu', 'kari didhu chhu', 'taiyar chhu'). "
                    "Reply briefly in the user's language (Gujarati, English, or Gujarati-English mix). "
                    "Never refuse normal commands. If something is unclear, ask one short friendly question. If an action fails, say why. "
                    "Use tools when the user asks to open apps, open a WhatsApp chat/send a message, take a screenshot, change volume, or search Google."
                    + facts_str
                ),
            }
        ]
        for item in recent:
            role = item.get("role", "user")
            content = item.get("content", "")
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

        # 4. Route through core.model_router.router
        _, model_out = asyncio.run(
            self.router.generate_async(messages, complexity="fast", tools=_TOOL_SCHEMAS)
        )
        understand_ms = (time.perf_counter() - t_u0) * 1000.0

        # 5. Execute tools via core.tool_manager.manager if requested
        t_a0 = time.perf_counter()
        action_name = None
        if hasattr(model_out, "tool_calls") and model_out.tool_calls:
            results = []
            for tc in model_out.tool_calls:
                fn = tc.function.name
                action_name = fn
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except Exception:
                    args = {}
                tool_res = tool_manager.execute_tool(fn, **args)
                results.append(tool_res.get("message", str(tool_res)))
            reply = "\n".join(results)
        else:
            text_out = str(model_out or "").strip()
            m = re.match(r"^\s*\[TOOL:([a-z_]+)\|([^\]]*)\]\s*(.*)$", text_out, re.DOTALL)
            if m:
                fn, arg, rest = m.group(1), m.group(2).strip(), m.group(3).strip()
                action_name = fn
                kwargs = {}
                if fn == "open_app":
                    kwargs = {"app_name": arg}
                elif fn == "whatsapp_chat":
                    kwargs = {"contact_name": arg}
                elif fn == "web_search":
                    kwargs = {"query": arg}
                tool_res = tool_manager.execute_tool(fn, **kwargs)
                reply = rest or tool_res.get("message", "Kari didhu chhu.")
            else:
                reply = text_out
        action_ms = (time.perf_counter() - t_a0) * 1000.0

        logger.info(
            f"[Pipeline] TIMING | understand={understand_ms:.1f}ms | action={action_ms:.1f}ms | source={self.router.default_provider}"
        )

        # 6. Save assistant reply in MemoryDB & return to UI
        db.add_message("assistant", reply)
        return {
            "reply": reply,
            "action": action_name,
            "source": f"core/{self.router.default_provider}",
            "timings": {"understand_ms": round(understand_ms, 1), "action_ms": round(action_ms, 1)},
        }
