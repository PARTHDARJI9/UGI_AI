"""
PENTHER PC — Central AI Brain (Phase 3)
Handles natural Gujarati, English, and Gujarati-English mixed conversations,
context-aware intent understanding, multi-step planning, model selection,
and graceful offline fallback when OPENAI_API_KEY is missing or offline.
"""

import os
import re
from datetime import datetime

from ui.penther_pc.services import PersistenceService, WindowsControlService


class AiBrain:
    MODELS = ["Ollama (Local Free AI)", "gpt-4o-mini", "gpt-4o", "Offline Local Brain"]

    def __init__(self, store: PersistenceService):
        self.store = store
        self.history: list[dict] = []
        self.selected_model: str = self.store.state.get("ai_model", "Ollama (Local Free AI)")

    def set_model(self, model_name: str):
        if model_name in self.MODELS:
            self.selected_model = model_name
            self.store.state["ai_model"] = model_name
            self.store.save()

    def _ask_ollama(self, msgs: list[dict]) -> tuple[str | None, str]:
        """Query local Ollama server (RAM-safe, zero cost)."""
        import json
        import urllib.request
        from pathlib import Path
        try:
            from dotenv import load_dotenv
            load_dotenv(dotenv_path=Path(__file__).resolve().parents[2] / ".env", override=True)
        except Exception:
            pass

        host = (os.getenv("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
        model = (os.getenv("OLLAMA_MODEL") or "qwen2.5:1.5b").strip()
        try:
            req = urllib.request.Request(
                f"{host}/api/chat",
                data=json.dumps({"model": model, "messages": msgs, "stream": False}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            ans = ((data.get("message") or {}).get("content") or "").strip()
            if ans:
                return ans, f"Ollama ({model})"
        except Exception:
            pass
        return None, ""

    def _get_api_key(self) -> str:
        try:
            from pathlib import Path
            from dotenv import load_dotenv
            env_path = Path(__file__).resolve().parents[2] / ".env"
            load_dotenv(dotenv_path=env_path, override=True)
        except Exception:
            pass
        return (os.getenv("OPENAI_API_KEY") or "").strip()

    def process(self, user_text: str, confirm_callback=None) -> dict:
        """
        Processes natural input and returns:
        {
            "reply": str,
            "action": str | None,
            "needs_confirmation": bool,
            "plan_steps": list[str],
            "source": "OpenAI" | "Local Brain",
        }
        """
        raw = user_text.strip()
        if not raw:
            return {"reply": "કૃપા કરીને કંઈક લખો અથવા બોલો.", "action": None, "needs_confirmation": False, "plan_steps": [], "source": "Local Brain"}

        lower = raw.lower()
        self.history.append({"role": "user", "content": raw, "time": datetime.now().strftime("%H:%M")})
        del self.history[:-20]

        # 1. Direct Windows Action Routing (Natural Gujarati / Hinglish / English)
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

        # Open <App> and optionally search
        m_open_search = re.search(r"(?:open|kholo|khol|ખોલ)\s+([a-zA-Z0-9_]+)\s+(?:and|ane|અને)\s+(?:search|શોધ)\s+(.+)", raw, re.IGNORECASE)
        if m_open_search:
            app_name = m_open_search.group(1).strip()
            query = m_open_search.group(2).strip()
            r1 = WindowsControlService.launch_pc_app(app_name)
            import webbrowser
            webbrowser.open(f"https://www.google.com/search?q={query}")
            return self._finish(f"{r1}\nઅને Google પર '{query}' સર્ચ કર્યું.", "Local Brain", action="open_and_search", plan_steps=[f"Open {app_name}", f"Search '{query}'"])

        if lower.startswith("open ") or "khol" in lower or "ખોલ" in lower:
            target = re.sub(r"(?i)\b(open|launch|kholo|khol|ખોલો|ખોલ|app)\b", "", raw).strip()
            if target:
                res = WindowsControlService.launch_pc_app(target)
                return self._finish(res, "Local Brain", action="open_app")

        if lower.startswith("search ") or "શું છે" in lower or "શોધ" in lower:
            q = re.sub(r"(?i)\b(search|google|on google|par|પર|શોધ)\b", "", raw).strip() or raw
            import webbrowser
            webbrowser.open(f"https://www.google.com/search?q={q}")
            return self._finish(f"Google પર '{q}' સર્ચ કર્યું.", "Local Brain", action="web_search")

        if any(k in lower for k in ["find file", "search file", "ફાઇલ શોધ"]):
            return self._finish("File Intelligence મોડ્યુલ ખોલું છું — ત્યાંથી ફાઇલ નામ કે કન્ટેન્ટથી શોધી શકાશે.", "Local Brain", action="open_file_intel")

        # 2. Safe arithmetic
        if re.fullmatch(r"[0-9+\-*/().\s]+", lower):
            try:
                val = eval(lower, {"__builtins__": {}}, {})
                return self._finish(f"જવાબ: {val}", "Local Brain")
            except Exception:
                pass

        # 3. Online / Local Ollama LLM Brain
        msgs = [
            {
                "role": "system",
                "content": (
                    "You are PENTHER, Parth's intelligent Windows AI assistant. "
                    "Reply concisely and naturally in the user's language (Gujarati, English, or Gujarati-English mix). "
                    "Never invent fake system actions."
                ),
            }
        ]
        for h in self.history[-6:]:
            msgs.append({"role": h["role"], "content": h["content"]})

        if self.selected_model == "Ollama (Local Free AI)":
            ans, src = self._ask_ollama(msgs)
            if ans:
                return self._finish(ans, src)

        api_key = self._get_api_key()
        if api_key and len(api_key) > 20 and self.selected_model not in ("Offline Local Brain", "Ollama (Local Free AI)"):
            try:
                from openai import OpenAI
                client = OpenAI(api_key=api_key, timeout=12.0)
                resp = client.chat.completions.create(model=self.selected_model, messages=msgs, max_tokens=280)
                ans = (resp.choices[0].message.content or "").strip()
                if ans:
                    return self._finish(ans, f"OpenAI ({self.selected_model})")
            except Exception:
                # Auto-fallback to free local Ollama if OpenAI fails/exhausted
                ans, src = self._ask_ollama(msgs)
                if ans:
                    return self._finish(ans, src)
                return self._finish(
                    "ઓનલાઇન AI કનેક્ટ ન થયું. લોકલ મોડમાં તમે Open WhatsApp/Chrome, Search Google, Screenshot, Screen AI, કે Gesture Control વાપરી શકો છો.",
                    "Local Brain (Offline Fallback)",
                )

        if self.selected_model != "Offline Local Brain":
            ans, src = self._ask_ollama(msgs)
            if ans:
                return self._finish(ans, src)

        # 4. Friendly offline conversational fallback
        if any(g in lower for g in ["hey", "hi", "hello", "હાય", "હેલો", "કેમ છો", "kem cho"]):
            return self._finish(
                "બોલો Parth! હું તૈયાર છું. તમે કહો તે કામ કરી આપું — Open WhatsApp, Search Google, Explain screen, Gesture AI, કે Screenshot.",
                "Local Brain",
            )

        return self._finish(
            f"સમજાયું Parth (\"{raw}\"). અત્યારે લોકલ AI Brain સક્રિય છે — વધારાના ઓનલાઇન જવાબો માટે .env માં OPENAI_API_KEY સેટ કરી શકો છો.",
            "Local Brain",
        )

    def _finish(self, reply: str, source: str, action: str | None = None, plan_steps: list[str] | None = None) -> dict:
        self.history.append({"role": "assistant", "content": reply, "time": datetime.now().strftime("%H:%M")})
        return {
            "reply": reply,
            "action": action,
            "needs_confirmation": False,
            "plan_steps": plan_steps or [],
            "source": source,
        }
