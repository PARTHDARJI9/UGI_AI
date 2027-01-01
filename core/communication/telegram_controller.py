import os
import time
import threading
import requests
import pyautogui
import io
from datetime import datetime
from logs.logger import logger
from config.settings import settings

class TelegramRemoteController:
    """Two-Way Telegram Remote Control Bot for UGI AI."""
    
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        _env_pin = os.getenv("UGI_MOBILE_PIN", "").strip()
        self.auth_pin = _env_pin if (_env_pin and _env_pin != "0000") else ""
        self.running = False
        self.thread = None
        self.last_update_id = 0
        
    def start(self):
        if not self.token or self.token == "YOUR_BOT_TOKEN":
            logger.warning("[TelegramController] No valid TELEGRAM_BOT_TOKEN set. Remote Bot disabled.")
            return
            
        if self.running:
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._polling_loop, daemon=True, name="TelegramBotThread")
        self.thread.start()
        logger.info("[TelegramController] Two-Way Telegram Remote Control Bot started.")

    def stop(self):
        self.running = False

    def _send_message(self, chat_id: str, text: str):
        try:
            url = f"https://api.telegram.org/bot{self.token}/sendMessage"
            requests.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}, timeout=10)
        except Exception as e:
            logger.error(f"[TelegramController] Send message error: {e}")

    def _send_photo(self, chat_id: str, photo_bytes: bytes, caption: str = ""):
        try:
            url = f"https://api.telegram.org/bot{self.token}/sendPhoto"
            files = {"photo": ("screenshot.png", photo_bytes, "image/png")}
            requests.post(url, data={"chat_id": chat_id, "caption": caption}, files=files, timeout=15)
        except Exception as e:
            logger.error(f"[TelegramController] Send photo error: {e}")

    def _polling_loop(self):
        while self.running:
            try:
                url = f"https://api.telegram.org/bot{self.token}/getUpdates"
                params = {"offset": self.last_update_id + 1, "timeout": 20}
                res = requests.get(url, params=params, timeout=25)
                
                if res.status_code == 200:
                    updates = res.json().get("result", [])
                    for update in updates:
                        self.last_update_id = update["update_id"]
                        msg = update.get("message", {})
                        text = msg.get("text", "").strip()
                        chat = msg.get("chat", {})
                        chat_id = str(chat.get("id", ""))
                        
                        if text and chat_id:
                            self._handle_command(chat_id, text)
            except Exception as e:
                logger.debug(f"[TelegramController] Polling cycle info: {e}")
                time.sleep(5)
                
    def _handle_command(self, chat_id: str, text: str):
        logger.info(f"[TelegramController] Received command from {chat_id}: {text}")
        
        # 1. Pairing & Authentication
        if text.startswith("/pair") or text.startswith("/start"):
            parts = text.split()
            pin = parts[1] if len(parts) > 1 else ""
            if pin == self.auth_pin or not self.chat_id:
                self.chat_id = chat_id
                os.environ["TELEGRAM_CHAT_ID"] = chat_id
                self._send_message(chat_id, "✅ *UGI AI Remote Control Paired Successfully!*\n\nAvailable commands:\n• `/status` - System & Hardware Telemetry\n• `/screenshot` - Capture current PC screen\n• `/lock` - Lock Windows workstation\n• `/run <command>` - Execute PowerShell\n• `/ask <prompt>` - Talk to UGI AI Brain\n• `/help` - Show command manual")
            else:
                self._send_message(chat_id, "❌ *Unauthorized.* Please supply valid PIN: `/pair <PIN>`")
            return

        # Verification check
        if self.chat_id and chat_id != self.chat_id:
            self._send_message(chat_id, "⛔ Access Denied. This UGI terminal is paired to another device.")
            return

        # 2. Command Dispatching
        cmd_lower = text.lower()
        if cmd_lower == "/status":
            from mobile.system_monitor import SystemMonitor
            stats = SystemMonitor.get_stats()
            reply = (
                f"🖥️ *UGI System Telemetry*\n"
                f"• CPU Load: `{stats['cpu']}%`\n"
                f"• RAM Usage: `{stats['ram_text']} ({stats['ram_percent']}%)`\n"
                f"• Uptime: `{stats['uptime']}`\n"
                f"• Battery: `{stats['battery']}%` ({'Plugged' if stats['is_plugged'] else 'Discharging'})\n"
                f"• Time: `{datetime.now().strftime('%H:%M:%S')}`"
            )
            self._send_message(chat_id, reply)

        elif cmd_lower == "/screenshot":
            self._send_message(chat_id, "📸 Capturing screen...")
            try:
                img = pyautogui.screenshot()
                buf = io.BytesIO()
                img.save(buf, format="PNG")
                buf.seek(0)
                self._send_photo(chat_id, buf.getvalue(), f"Desktop Screen • {datetime.now().strftime('%H:%M:%S')}")
            except Exception as e:
                self._send_message(chat_id, f"❌ Screenshot failed: {e}")

        elif cmd_lower == "/lock":
            import ctypes
            ctypes.windll.user32.LockWorkStation()
            self._send_message(chat_id, "🔒 *Workstation has been locked.*")

        elif text.startswith("/run "):
            import shlex, subprocess
            from core.pipeline.chat_pipeline import CoreChatPipeline
            command = text[5:].strip()
            try:
                argv = shlex.split(command, posix=False)
            except ValueError as exc:
                self._send_message(chat_id, f"❌ Command parse error: {exc}")
                return
            validated = CoreChatPipeline._validate_safe_command(argv)
            if not validated:
                self._send_message(chat_id, "❌ Suraksha mate aa command allow nathi.")
                return
            res = subprocess.run(validated, shell=False, capture_output=True, text=True, timeout=15)
            output = (res.stdout or res.stderr or "").strip()
            self._send_message(chat_id, f"```\n{output[:3500]}\n```")

        elif text.startswith("/ask "):
            query = text[5:].strip()
            self._send_message(chat_id, f"🧠 Thinking: _{query}_...")
            try:
                import asyncio
                from core.model_router.router import model_router
                async def ask_brain():
                    return await model_router.generate(
                        prompt=query,
                        system_prompt="You are UGI, a high-intelligence AI personal assistant. Answer clearly and concisely.",
                        complexity="fast"
                    )
                reply = asyncio.run(ask_brain())
                self._send_message(chat_id, f"🤖 *UGI:*\n{reply}")
            except Exception as e:
                self._send_message(chat_id, f"❌ AI Brain Error: {e}")

        elif cmd_lower == "/help":
            self._send_message(chat_id, "📖 *UGI Remote Control Manual*\n\n• `/status` - Hardware CPU/RAM\n• `/screenshot` - Live Desktop View\n• `/lock` - Instantly lock PC\n• `/run <cmd>` - Remote Command\n• `/ask <text>` - Ask AI Brain\n• `/pair <pin>` - Re-pair session")

        else:
            # Fallback to AI conversational query
            try:
                import asyncio
                from core.model_router.router import model_router
                async def ask_brain():
                    return await model_router.generate(
                        prompt=text,
                        system_prompt="You are UGI, an AI assistant responding to a Telegram remote user. Keep answers concise.",
                        complexity="fast"
                    )
                reply = asyncio.run(ask_brain())
                self._send_message(chat_id, f"🤖 {reply}")
            except Exception as e:
                self._send_message(chat_id, f"Received: {text}\n(Send `/help` for system commands)")

telegram_controller = TelegramRemoteController()
