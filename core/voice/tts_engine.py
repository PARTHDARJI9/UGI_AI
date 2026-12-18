import os
import io
import time
import asyncio
import hashlib
import queue
import threading
import tempfile
import aiohttp
import edge_tts
from typing import Optional

from config.settings import settings
from logs.logger import logger
from core.pipeline.state_manager import AssistantState
from core.orchestration.event_bus import event_bus
from dotenv import load_dotenv

load_dotenv()

class SentenceBuffer:
    """
    Sentence-level aggregator for streaming AI tokens.
    Prevents choppy word-by-word speech by only yielding complete, natural sentences.
    """
    def __init__(self):
        self.buffer = ""
        self.delimiters = [".", "?", "!", "।", "\n", "...", "…"]

    def add_token(self, token: str) -> list[str]:
        """Adds a token/word chunk and returns any completed sentences."""
        self.buffer += token
        sentences = []
        
        while True:
            first_delim_idx = -1
            chosen_delim_len = 0
            for d in self.delimiters:
                idx = self.buffer.find(d)
                if idx != -1:
                    if first_delim_idx == -1 or idx < first_delim_idx:
                        first_delim_idx = idx
                        chosen_delim_len = len(d)
                        
            if first_delim_idx != -1:
                end_pos = first_delim_idx + chosen_delim_len
                sentence = self.buffer[:end_pos].strip()
                self.buffer = self.buffer[end_pos:].strip()
                if sentence:
                    sentences.append(sentence)
            elif len(self.buffer) > 120:
                # Clause boundary fallback for long unpunctuated responses
                comma_idx = -1
                for c in [",", "،", " - ", ";", " "]:
                    ci = self.buffer[:120].rfind(c)
                    if ci > 40:
                        comma_idx = ci + len(c)
                        break
                if comma_idx != -1:
                    sentence = self.buffer[:comma_idx].strip()
                    self.buffer = self.buffer[comma_idx:].strip()
                    if sentence:
                        sentences.append(sentence)
                else:
                    break
            else:
                break
                
        return sentences

    def flush(self) -> list[str]:
        """Flushes any remaining text as a final sentence."""
        remaining = self.buffer.strip()
        self.buffer = ""
        if remaining:
            return [remaining]
        return []


class StreamingTTS:
    """
    Natural, Non-Choppy TTS Engine with Sentence Buffering,
    Persistent Audio Playback, and Immediate Barge-In Cancellation.
    """
    def __init__(self, state_manager, audio_queue=None):
        self.state_manager = state_manager
        self.audio_queue = audio_queue
        self.cache_dir = os.path.join(settings.BASE_DIR, "data", "tts_cache")
        if settings.TTS_CACHE_ENABLED:
            os.makedirs(self.cache_dir, exist_ok=True)
            
        self._tts_queue = queue.Queue()
        self._is_worker_running = True
        self._current_audio_playing = False
        
        # Initialize pygame audio mixer once and keep it alive
        self._init_audio_mixer()
        
        # Start background consumer thread for FIFO TTS queue
        self._worker_thread = threading.Thread(target=self._tts_consumer_loop, daemon=True, name="TTSWorker")
        self._worker_thread.start()

    def _init_audio_mixer(self):
        try:
            os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
            import pygame
            if not pygame.mixer.get_init():
                try:
                    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
                except Exception:
                    pygame.mixer.init()
        except Exception as e:
            logger.error(f"[TTS] Pygame mixer init error: {e}")

    def detect_language_voice(self, text: str) -> str:
        """Determines best voice based on script characters instantly."""
        has_gujarati = any('\u0A80' <= c <= '\u0AFF' for c in text)
        has_devanagari = any('\u0900' <= c <= '\u097F' for c in text)
        
        if has_gujarati:
            return settings.TTS_DEFAULT_VOICE_GU or "gu-IN-DhwaniNeural"
        elif has_devanagari:
            return settings.TTS_DEFAULT_VOICE_HI or "hi-IN-SwaraNeural"
        else:
            return settings.TTS_DEFAULT_VOICE_EN or "en-US-JennyNeural"

    def _get_cache_path(self, text: str, voice: str) -> str:
        data_string = f"{text}_{voice}"
        file_hash = hashlib.md5(data_string.encode('utf-8')).hexdigest()
        return os.path.join(self.cache_dir, f"{file_hash}.mp3")

    async def speak(self, text: str):
        """Processes and speaks complete text smoothly."""
        if not text or not str(text).strip() or self.state_manager.is_interrupted():
            return

        t_start = time.time()
        logger.info(f"[TTS_START] Enqueuing speech: '{text}'")
        
        # Split text into meaningful sentences
        buffer = SentenceBuffer()
        sentences = buffer.add_token(text) + buffer.flush()
        
        for s in sentences:
            if self.state_manager.is_interrupted():
                self.stop_current_speech()
                break
            await self._speak_sentence(s)

        elapsed = int((time.time() - t_start) * 1000)
        logger.info(f"[TTS_END] Speech completed in {elapsed}ms")

    async def _speak_sentence(self, sentence: str):
        """Generates audio for a single complete sentence and plays it without glitches."""
        if self.state_manager.is_interrupted():
            return
            
        voice = self.detect_language_voice(sentence)
        cache_path = self._get_cache_path(sentence, voice)
        
        audio_bytes = None
        if settings.TTS_CACHE_ENABLED and os.path.exists(cache_path):
            try:
                with open(cache_path, "rb") as f:
                    audio_bytes = f.read()
            except Exception:
                audio_bytes = None

        if not audio_bytes:
            # Generate with Edge-TTS using timeout protection
            try:
                communicate = edge_tts.Communicate(sentence, voice, rate="+5%")
                mp3_data = io.BytesIO()
                
                async def _fetch():
                    async for chunk in communicate.stream():
                        if self.state_manager.is_interrupted():
                            return
                        if chunk["type"] == "audio":
                            mp3_data.write(chunk["data"])

                await asyncio.wait_for(_fetch(), timeout=15.0)
                audio_bytes = mp3_data.getvalue()
                
                if settings.TTS_CACHE_ENABLED and audio_bytes:
                    try:
                        with open(cache_path, "wb") as f:
                            f.write(audio_bytes)
                    except Exception:
                        pass
            except Exception as e:
                logger.warning(f"[TTS] Edge-TTS fetch failed or timed out: {e}")
                audio_bytes = None

        if audio_bytes:
            await self._play_audio_bytes(audio_bytes, cache_path if os.path.exists(cache_path) else None)
        else:
            # 100% Offline SAPI fallback
            self._play_offline_sapi(sentence)

    async def _play_audio_bytes(self, audio_bytes: bytes, cache_path: str = None):
        """Plays audio data smoothly without glitching, clipping, or buffer underrun."""
        import pygame
        self._init_audio_mixer()
        
        play_path = cache_path
        temp_file = None
        if not play_path or not os.path.exists(play_path):
            try:
                temp_dir = os.path.join(settings.BASE_DIR, "data", "tts_cache")
                os.makedirs(temp_dir, exist_ok=True)
                temp_file = os.path.join(temp_dir, f"play_{os.getpid()}_{int(time.time()*1000)}.mp3")
                with open(temp_file, "wb") as f:
                    f.write(audio_bytes)
                play_path = temp_file
            except Exception:
                play_path = None

        try:
            if play_path and os.path.exists(play_path):
                pygame.mixer.music.load(play_path)
            else:
                mp3_io = io.BytesIO(audio_bytes)
                pygame.mixer.music.load(mp3_io)
            
            # Transition to SPEAKING right as audio starts
            self.state_manager.transition_to(AssistantState.SPEAKING, "Audio Playback Started")
            self._current_audio_playing = True
            pygame.mixer.music.play()
            
            while pygame.mixer.music.get_busy():
                if self.state_manager.is_interrupted():
                    pygame.mixer.music.stop()
                    logger.info("[TTS] Interrupted! Playback halted immediately.")
                    break
                await asyncio.sleep(0.02)
                
            # Allow audio hardware buffer to finish playing trailing syllable
            if not self.state_manager.is_interrupted():
                await asyncio.sleep(0.08)
                
        except Exception as e:
            logger.error(f"[TTS] Playback error: {e}")
        finally:
            self._current_audio_playing = False
            if temp_file and os.path.exists(temp_file):
                def _cleanup(p):
                    time.sleep(0.5)
                    try:
                        if os.path.exists(p):
                            os.remove(p)
                    except Exception:
                        pass
                threading.Thread(target=_cleanup, args=(temp_file,), daemon=True).start()

    def _play_offline_sapi(self, text: str):
        """Fast offline voice fallback using Windows SAPI."""
        try:
            import win32com.client
            import pythoncom
            pythoncom.CoInitialize()
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            self.state_manager.transition_to(AssistantState.SPEAKING, "Offline SAPI Started")
            speaker.Speak(text)
        except Exception as e:
            logger.error(f"[TTS] SAPI fallback failed: {e}")

    def stop_current_speech(self):
        """Immediately halts any playing audio and clears pending queues (Barge-in)."""
        try:
            import pygame
            if pygame.mixer.get_init():
                pygame.mixer.music.stop()
        except Exception:
            pass
        while not self._tts_queue.empty():
            try:
                self._tts_queue.get_nowait()
            except queue.Empty:
                break
        self._current_audio_playing = False
        logger.info("[TTS] Speech queue cleared and audio stopped.")

    def _tts_consumer_loop(self):
        """Background FIFO worker for queued sentence synthesis."""
        while self._is_worker_running:
            try:
                item = self._tts_queue.get(timeout=0.1)
                if item is None:
                    break
            except queue.Empty:
                continue

    def stop(self):
        self._is_worker_running = False
        try:
            self._tts_queue.put_nowait(None)
        except Exception:
            pass
        self.stop_current_speech()


class TTSEngine:
    """
    Central Asynchronous TTS Engine for Orchestrator integration.
    Subscribes to AI event bus and handles streaming/completed response vocalization.
    """
    def __init__(self):
        self.tts_provider = os.getenv("TTS_PROVIDER", "edge-tts").lower()
        self.elevenlabs_api_key = os.getenv("ELEVENLABS_API_KEY", "")
        self.elevenlabs_voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
        self.edge_voice = getattr(settings, 'TTS_DEFAULT_VOICE_GU', 'gu-IN-DhwaniNeural')
        
        self.is_speaking = False
        self._init_audio_mixer()
        self.sentence_queue = asyncio.Queue()
        self.current_buffer = ""
        self.consumer_task = None

    def _init_audio_mixer(self):
        try:
            os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except Exception:
            pass

    async def start(self):
        """Starts the TTS engine and subscribes to AI responses."""
        logger.info(f"[TTSEngine] Starting up (Provider: {self.tts_provider})...")
        event_bus.subscribe("ai_response_generated", self.on_ai_response)
        event_bus.subscribe("ai_response_stream_chunk", self.on_stream_chunk)
        self.consumer_task = asyncio.create_task(self._consume_queue())

    async def on_stream_chunk(self, details: dict):
        """Callback for incoming streaming text chunks."""
        chunk = details.get("chunk", "")
        source = details.get("source", "voice")
        if not chunk or source != "voice":
            return
            
        self.current_buffer += chunk
        
        # Check for sentence endings
        import re
        match = re.search(r'([.!?\n])(\s+|$)', self.current_buffer)
        if match:
            end_idx = match.end()
            sentence = self.current_buffer[:end_idx].strip()
            if sentence:
                await self.sentence_queue.put(sentence)
            self.current_buffer = self.current_buffer[end_idx:]

    async def on_ai_response(self, details: dict):
        """Callback triggered when the AI completes a response."""
        text = details.get("text", "")
        source = details.get("source", "voice")
        
        # Flush any remaining buffer text when response is fully generated
        if self.current_buffer.strip():
            await self.sentence_queue.put(self.current_buffer.strip())
            self.current_buffer = ""

    async def _consume_queue(self):
        """Background task that continuously plays sentences from the queue."""
        while True:
            sentence = await self.sentence_queue.get()
            if sentence:
                await self.speak(sentence)
            self.sentence_queue.task_done()

    async def speak(self, text: str):
        """Routes TTS generation to the configured provider."""
        if not text:
            return
            
        import re
        clean_text = re.sub(r'\[Emotion:[^\]]+\]\s*', '', text).strip()
        if not clean_text:
            return
            
        logger.info(f"[TTSEngine] Speaking: {clean_text}")
        self.is_speaking = True
        
        try:
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
            temp_path = temp_file.name
            temp_file.close()

            # Try ElevenLabs if configured
            if self.tts_provider == "elevenlabs" and self.elevenlabs_api_key:
                success = await self._generate_elevenlabs(clean_text, temp_path)
                if not success:
                    logger.warning("[TTSEngine] ElevenLabs failed, falling back to edge-tts.")
                    await self._generate_edge_tts(clean_text, temp_path)
            else:
                await self._generate_edge_tts(clean_text, temp_path)
            
            # Play TTS
            if os.path.exists(temp_path) and os.path.getsize(temp_path) > 0:
                import pygame
                pygame.mixer.music.load(temp_path)
                pygame.mixer.music.play()
                
                while pygame.mixer.music.get_busy():
                    await asyncio.sleep(0.1)
                    
                pygame.mixer.music.unload()
            
            if os.path.exists(temp_path):
                os.remove(temp_path)
                
        except Exception as e:
            logger.error(f"[TTSEngine] Error during TTS: {e}")
        finally:
            self.is_speaking = False

    async def _generate_edge_tts(self, text: str, output_path: str):
        communicate = edge_tts.Communicate(text, self.edge_voice)
        await communicate.save(output_path)
        
    async def _generate_elevenlabs(self, text: str, output_path: str) -> bool:
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.elevenlabs_voice_id}"
        headers = {
            "xi-api-key": self.elevenlabs_api_key,
            "Content-Type": "application/json"
        }
        data = {
            "text": text,
            "model_id": "eleven_multilingual_v2",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, headers=headers) as response:
                    if response.status == 200:
                        with open(output_path, 'wb') as f:
                            f.write(await response.read())
                        return True
                    else:
                        logger.error(f"[TTSEngine] ElevenLabs HTTP Error {response.status}: {await response.text()}")
                        return False
        except Exception as e:
            logger.error(f"[TTSEngine] ElevenLabs Exception: {e}")
            return False

tts_engine = TTSEngine()

__all__ = [
    "SentenceBuffer",
    "StreamingTTS",
    "TTSEngine",
    "tts_engine",
]
