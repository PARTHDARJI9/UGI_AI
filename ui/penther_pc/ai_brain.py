"""
PENTHER PC — Central AI Brain (Upgraded: Stonic-Level & Beyond)
Features:
- 4 Customizable AI Personality Modes (Jarvis, Buddy, Witty, Gujarati Desi)
- Auto-Learning Personal Memory (remembers user facts across sessions)
- Live Web Search (DuckDuckGo, zero API key needed) + AI Summarization
- Natural LLM Tool Calling ([TOOL:name|arg]) so any natural phrasing triggers actions
- Streaming Ollama & OpenAI responses + Graceful Offline Fallback
"""

from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Callable

from ui.penther_pc.services import PersistenceService, WindowsControlService


class AiBrain:
    MODELS = ["Ollama (Local Free AI)", "gpt-4o-mini", "gpt-4o", "Offline Local Brain"]

    PERSONALITIES = {
        "Jarvis (Pro)": "You are PENTHER, a calm, sharp, ultra-capable Jarvis-style AI assistant. Be crisp, confident, and helpful.",
        "Buddy (Friendly)": "You are PENTHER, Parth's warm, friendly best-buddy AI assistant. Talk naturally like a supportive friend.",
        "Witty (Smart)": "You are PENTHER, a clever AI assistant with light wit and sharp, concise answers.",
        "Gujarati Desi": "You are PENTHER, a friendly Gujarati AI companion. Reply naturally in simple Gujarati or Gujarati-English mix.",
    }

    def __init__(self, store: PersistenceService):
        self.store = store
        self.history: list[dict] = []
        self.selected_model: str = self.store.state.get("ai_model", "Ollama (Local Free AI)")
        self.personality: str = self.store.state.get("ai_personality", "Jarvis (Pro)")

    def set_model(self, model_name: str):
        if model_name in self.MODELS:
            self.selected_model = model_name
            self.store.state["ai_model"] = model_name
            self.store.save()

    def set_personality(self, name: str):
        if name in self.PERSONALITIES:
            self.personality = name
            self.store.state["ai_personality"] = name
            self.store.save()

    def _extract_and_save_memory(self, raw: str):
        """Automatically learn personal facts from natural conversation."""
        patterns = [
            r"(?i)\b(?:remember that|note that|yaad rakhje)\s+(.+)",
            r"(?i)\b(?:my name is|i am|mane)\s+([a-zA-Z0-9\s]{2,40})",
            r"(?i)\b(?:i like|i love|mane .* game che)\s+(.+)",
            r"(?:યાદ રાખજે|મારું નામ|મને .* ગમે છે)\s*(.*)",
        ]
        facts: list = self.store.state.setdefault("learned_facts", [])
        for pat in patterns:
            if re.search(pat, raw):
                clean = raw.strip()[:160]
                if clean and clean not in facts:
                    facts.insert(0, clean)
                    del facts[30:]
                    self.store.save()
                break

    def _live_web_search(self, query: str) -> str:
        """Fetch live web snippets via DuckDuckGo Lite without any API key."""
        try:
            url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
            snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', html, re.DOTALL)
            cleaned = [re.sub(r"<[^>]+>", "", s).strip() for s in snippets[:4]]
            cleaned = [c for c in cleaned if c]
            return "\n".join(f"- {c}" for c in cleaned)
        except Exception:
            return ""

    def _needs_live_web(self, lower: str) -> bool:
        triggers = [
            "today", "latest", "news", "weather", "price", "score", "live",
            "current", "આજે", "સમાચાર", "ભાવ", "હવામાન", "તાપમાન", "કોણ છે", "who is",
        ]
        return any(t in lower for t in triggers)

    def _build_messages(self, web_context: str = "") -> list[dict]:
        persona_prompt = self.PERSONALITIES.get(self.personality, self.PERSONALITIES["Jarvis (Pro)"])
        facts = self.store.state.get("learned_facts", [])[:8]
        mem_block = ("\nUser Memory Facts:\n- " + "\n- ".join(facts)) if facts else ""
        web_block = (f"\nLive Web Search Results (use to answer accurately):\n{web_context}") if web_context else ""
        tools_block = (
            "\nIf the user wants a PC action, you may include ONE tag at the very start of your reply:\n"
            "[TOOL:open_app|app_name] or [TOOL:whatsapp_chat|contact_name] or [TOOL:screenshot|] or [TOOL:volume_up|] or [TOOL:volume_down|] or [TOOL:mute|] or [TOOL:web_search|query]\n"
            "Otherwise, answer directly and naturally in the user's language (Gujarati, English, or Gujarati-English mix). Never say a command is missing."
        )
        msgs = [{"role": "system", "content": persona_prompt + mem_block + web_block + tools_block}]
        for h in self.history[-6:]:
            msgs.append({"role": h["role"], "content": h["content"]})
        return msgs

    def _load_env(self):
        try:
            from dotenv import load_dotenv
            env_path = Path(__file__).resolve().parents[2] / ".env"
            load_dotenv(dotenv_path=env_path, override=True)
        except Exception:
            pass

    def _ask_ollama(self, msgs: list[dict], on_token: Callable[[str], None] | None = None) -> tuple[str | None, str]:
        """Query local Ollama server with optional token streaming (RAM-safe, zero cost)."""
        self._load_env()
        host = (os.getenv("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
        model = (os.getenv("OLLAMA_MODEL") or "qwen2.5:1.5b").strip()
        use_stream = on_token is not None
        try:
            req = urllib.request.Request(
                f"{host}/api/chat",
                data=json.dumps({"model": model, "messages": msgs, "stream": use_stream}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                if use_stream:
                    parts: list[str] = []
                    for raw_line in resp:
                        if not raw_line.strip():
                            continue
                        chunk = json.loads(raw_line.decode("utf-8"))
                        tok = ((chunk.get("message") or {}).get("content") or "")
                        if tok:
                            parts.append(tok)
                            on_token(tok)
                    ans = "".join(parts).strip()
                else:
                    data = json.loads(resp.read().decode("utf-8"))
                    ans = ((data.get("message") or {}).get("content") or "").strip()
            if ans:
                return ans, f"Ollama ({model})"
        except Exception:
            pass
        return None, ""

    def _get_api_key(self) -> str:
        self._load_env()
        return (os.getenv("OPENAI_API_KEY") or "").strip()

    def _execute_tool_tag(self, text: str) -> tuple[str, str | None]:
        """Parse and execute [TOOL:name|arg] if the LLM chose a PC action."""
        m = re.match(r"^\s*\[TOOL:([a-z_]+)\|([^\]]*)\]\s*(.*)$", text, re.DOTALL)
        if not m:
            return text, None
        tool_name, arg, rest = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        action_res = None
        if tool_name == "open_app" and arg:
            action_res = WindowsControlService.launch_pc_app(arg)
        elif tool_name == "whatsapp_chat" and arg:
            action_res = WindowsControlService.open_whatsapp_chat(arg)
        elif tool_name == "screenshot":
            path = WindowsControlService.take_screenshot()
            action_res = f"Screenshot સેવ થઈ ગયો: {path}"
        elif tool_name == "volume_up":
            WindowsControlService.send_media_key(0xAF)
            action_res = "Volume વધારી દીધો."
        elif tool_name == "volume_down":
            WindowsControlService.send_media_key(0xAE)
            action_res = "Volume ઘટાડી દીધો."
        elif tool_name == "mute":
            WindowsControlService.send_media_key(0xAD)
            action_res = "Audio Mute/Unmute કર્યું."
        elif tool_name == "web_search" and arg:
            import webbrowser
            webbrowser.open(f"https://www.google.com/search?q={urllib.parse.quote(arg)}")
            action_res = f"Google પર '{arg}' ખોલ્યું."

        final_reply = rest or action_res or "Done!"
        return final_reply, tool_name

    def process_stream(self, user_text: str, on_token: Callable[[str], None], confirm_callback=None) -> dict:
        """Streaming version of process() for low-latency live UI & voice."""
        return self.process(user_text, confirm_callback=confirm_callback, on_token=on_token)

    def process(self, user_text: str, confirm_callback=None, on_token: Callable[[str], None] | None = None) -> dict:
        """Processes natural input with direct shortcuts, live web search, memory, and LLM tool calling."""
        raw = user_text.strip()
        if not raw:
            return {"reply": "કૃપા કરીને કંઈક લખો અથવા બોલો.", "action": None, "needs_confirmation": False, "plan_steps": [], "source": "Local Brain"}

        lower = raw.lower()
        self._extract_and_save_memory(raw)
        self.history.append({"role": "user", "content": raw, "time": datetime.now().strftime("%H:%M")})
        del self.history[:-20]

        # 1. Fast Direct Windows Action Routing
        if any(k in lower for k in ["lock pc", "lock my pc", "lock computer", "pc lock"]):
            if confirm_callback and not confirm_callback("Confirm Lock PC", "શું તમે ખરેખર PC Lock કરવા માંગો છો?"):
                return self._finish("PC Lock રદ કર્યું.", "Local Brain")
            WindowsControlService.lock_pc()
            return self._finish("PC Lock કરી દીધું છે.", "Local Brain", action="lock_pc")

        if any(k in lower for k in ["screenshot", "સ્ક્રીનશોટ"]):
            path = WindowsControlService.take_screenshot()
            return self._finish(f"Screenshot સેવ થઈ ગયો છે:\n{path}", "Local Brain", action="screenshot")

        if any(k in lower for k in ["what is happening on my screen", "what's on my screen", "explain screen", "screen samjav", "સ્ક્રીન સમજાવ", "આ સ્ક્રીન"]):
            info = WindowsControlService.get_foreground_window_info()
            guidance = WindowsControlService.build_screen_guidance(info)
            return self._finish(guidance, "Local Brain", action="screen_ai")

        if any(k in lower for k in ["increase volume", "volume up", "અવાજ વધાર"]):
            WindowsControlService.send_media_key(0xAF)
            return self._finish("Volume વધારી દીધો છે.", "Local Brain", action="volume_up")

        if any(k in lower for k in ["decrease volume", "volume down", "અવાજ ઘટાડ"]):
            WindowsControlService.send_media_key(0xAE)
            return self._finish("Volume ઘટાડી દીધો છે.", "Local Brain", action="volume_down")

        if "mute" in lower:
            WindowsControlService.send_media_key(0xAD)
            return self._finish("Audio Mute/Unmute કર્યું.", "Local Brain", action="mute")

        if any(k in lower for k in ["start gesture", "gesture on", "હાથના ઈશારા ચાલુ"]):
            return self._finish("Gesture AI ચાલુ કરી રહ્યો છું.", "Local Brain", action="start_gesture")

        if any(k in lower for k in ["stop gesture", "gesture off", "હાથના ઈશારા બંધ"]):
            return self._finish("Gesture AI બંધ કરી રહ્યો છું.", "Local Brain", action="stop_gesture")

        if "click here" in lower:
            return self._finish("Mouse click executed at current cursor.", "Local Brain", action="hybrid_click")

        # Smart WhatsApp Contact Chat Opener (Gujarati / Hinglish / English)
        if "whatsapp" in lower or "વોટ્સએપ" in lower:
            contact = self._extract_whatsapp_contact(raw)
            if contact:
                res = WindowsControlService.open_whatsapp_chat(contact)
                return self._finish(res, "Local Brain", action="whatsapp_chat")

        m_open_search = re.search(r"(?:open|kholo|khol|ખોલ)\s+([a-zA-Z0-9_]+)\s+(?:and|ane|અને)\s+(?:search|શોધ)\s+(.+)", raw, re.IGNORECASE)
        if m_open_search:
            app_name = m_open_search.group(1).strip()
            query = m_open_search.group(2).strip()
            r1 = WindowsControlService.launch_pc_app(app_name)
            import webbrowser
            webbrowser.open(f"https://www.google.com/search?q={urllib.parse.quote(query)}")
            return self._finish(f"{r1}\nઅને Google પર '{query}' સર્ચ કર્યું.", "Local Brain", action="open_and_search", plan_steps=[f"Open {app_name}", f"Search '{query}'"])

        if lower.startswith("open ") or "khol" in lower or "ખોલ" in lower:
            target = re.sub(r"(?i)\b(open|launch|kholo|khol|ખોલો|ખોલ|app)\b", "", raw).strip()
            if target:
                res = WindowsControlService.launch_pc_app(target)
                return self._finish(res, "Local Brain", action="open_app")

        if any(k in lower for k in ["find file", "search file", "ફાઇલ શોધ"]):
            return self._finish("File Intelligence મોડ્યુલ ખોલું છું — ત્યાંથી ફાઇલ નામ કે કન્ટેન્ટથી શોધી શકાશે.", "Local Brain", action="open_file_intel")

        # 2. Safe arithmetic
        if re.fullmatch(r"[0-9+\-*/().\s]+", lower):
            try:
                val = eval(lower, {"__builtins__": {}}, {})
                return self._finish(f"જવાબ: {val}", "Local Brain")
            except Exception:
                pass

        # 3. Live Web Search enrichment when asking current/news/weather/price info
        web_context = self._live_web_search(raw) if self._needs_live_web(lower) else ""
        msgs = self._build_messages(web_context=web_context)

        # 4. Ollama / OpenAI LLM Brain with Tool Calling
        if self.selected_model == "Ollama (Local Free AI)":
            ans, src = self._ask_ollama(msgs, on_token=on_token)
            if ans:
                reply, act = self._execute_tool_tag(ans)
                return self._finish(reply, src, action=act)

        api_key = self._get_api_key()
        if api_key and len(api_key) > 20 and self.selected_model not in ("Offline Local Brain", "Ollama (Local Free AI)"):
            try:
                from openai import OpenAI
                client = OpenAI(api_key=api_key, timeout=12.0)
                resp = client.chat.completions.create(model=self.selected_model, messages=msgs, max_tokens=280)
                ans = (resp.choices[0].message.content or "").strip()
                if ans:
                    reply, act = self._execute_tool_tag(ans)
                    return self._finish(reply, f"OpenAI ({self.selected_model})", action=act)
            except Exception:
                ans, src = self._ask_ollama(msgs, on_token=on_token)
                if ans:
                    reply, act = self._execute_tool_tag(ans)
                    return self._finish(reply, src, action=act)

        if self.selected_model != "Offline Local Brain":
            ans, src = self._ask_ollama(msgs, on_token=on_token)
            if ans:
                reply, act = self._execute_tool_tag(ans)
                return self._finish(reply, src, action=act)

        # 5. Web fallback if LLM unreachable
        if web_context:
            return self._finish(f"ઇન્ટરનેટ પરથી મળેલી માહિતી:\n{web_context}", "Live Web Search")

        return self._finish(
            "બોલો Parth! હું તૈયાર છું. તમે કોઈપણ સવાલ પૂછી શકો છો અથવા Open WhatsApp, Screenshot, Gesture AI જેવા કામ કહી શકો છો.",
            "Local Brain",
        )

    @staticmethod
    def _extract_whatsapp_contact(raw: str) -> str:
        """Extract contact name from phrases like 'whatsapp ma niket darji ni chat kholo'."""
        cleaned = re.sub(
            r"(?i)\b(whatsapp|web|ma|maa|in|on|open|launch|kholo|khol|chat|message|msg|ni|nu|na|ne|of|to|for|karo|batav)\b",
            " ",
            raw,
        )
        cleaned = re.sub(r"(?:વોટ્સએપમાં|વોટ્સએપ|માં|ની|નું|ના|ચેટ|ખોલો|ખોલ)", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" .,-:?'\"")
        return cleaned

    def _finish(self, reply: str, source: str, action: str | None = None, plan_steps: list[str] | None = None) -> dict:
        self.history.append({"role": "assistant", "content": reply, "time": datetime.now().strftime("%H:%M")})
        return {
            "reply": reply,
            "action": action,
            "needs_confirmation": False,
            "plan_steps": plan_steps or [],
            "source": source,
        }
