import os
import io
import asyncio
import hashlib
import edge_tts
from langdetect import detect, DetectorFactory
from config.settings import settings
from logs.logger import logger

# Ensure consistent language detection
DetectorFactory.seed = 0

class StreamingTTS:
    def __init__(self, state_manager, audio_queue):
        self.state_manager = state_manager
        self.audio_queue = audio_queue
        
        # Cache directory setup
        self.cache_dir = os.path.join(settings.BASE_DIR, "data", "tts_cache")
        if settings.TTS_CACHE_ENABLED:
            os.makedirs(self.cache_dir, exist_ok=True)

    def detect_language_voice(self, text: str) -> str:
        """Detects the language of the text and returns the corresponding Voice ID."""
        try:
            lang = detect(text)
            if lang == 'gu':
                return settings.TTS_DEFAULT_VOICE_GU
            elif lang == 'hi':
                return settings.TTS_DEFAULT_VOICE_HI
            else:
                return settings.TTS_DEFAULT_VOICE_EN
        except Exception as e:
            logger.warning(f"Language detection failed: {e}. Defaulting to English.")
            return settings.TTS_DEFAULT_VOICE_EN

    def _get_cache_path(self, text: str, voice: str) -> str:
        """Generates a secure MD5 hash for the text and voice combination."""
        data_string = f"{text}_{voice}"
        file_hash = hashlib.md5(data_string.encode('utf-8')).hexdigest()
        return os.path.join(self.cache_dir, f"{file_hash}.mp3")

    async def speak(self, text: str):
        """Streams TTS using Edge-TTS with async caching and language detection."""
        if self.state_manager.is_interrupted():
            return
            
        # Detect voice based on text
        voice = self.detect_language_voice(text)
        logger.info(f"Speaking (Edge-TTS) [{voice}]: {text}")
        
        # Check cache if enabled
        cache_path = None
        if settings.TTS_CACHE_ENABLED:
            cache_path = self._get_cache_path(text, voice)
            if os.path.exists(cache_path):
                logger.debug(f"TTS Cache hit: {cache_path}")
                try:
                    with open(cache_path, "rb") as f:
                        audio_data = f.read()
                    await self._play_mp3_data(audio_data)
                    return
                except Exception as e:
                    logger.error(f"Failed to read from TTS cache: {e}")
        
        # Attempt ElevenLabs if API key is present
        audio_bytes = None
        if settings.ELEVENLABS_API_KEY:
            logger.info("[TTS Pipeline] Attempting Primary TTS: ElevenLabs")
            try:
                import aiohttp
                voice_id = settings.ELEVENLABS_VOICE_ID or '21m00Tcm4TlvDq8ikWAM'
                url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/stream"
                headers = {
                    "Accept": "audio/mpeg",
                    "Content-Type": "application/json",
                    "xi-api-key": settings.ELEVENLABS_API_KEY
                }
                data = {
                    "text": text,
                    "model_id": "eleven_multilingual_v2",
                    "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}
                }
                async with aiohttp.ClientSession() as session:
                    async with session.post(url, json=data, headers=headers) as response:
                        if response.status == 200:
                            audio_bytes = await response.read()
                        else:
                            logger.warning(f"ElevenLabs failed with status {response.status}, falling back to Edge-TTS.")
            except Exception as e:
                logger.warning(f"ElevenLabs error: {e}, falling back to Edge-TTS.")

        # Generation with Edge-TTS as fallback
        if not audio_bytes:
            logger.info("[TTS Pipeline] Attempting Secondary TTS: Edge-TTS")
            try:
                communicate = edge_tts.Communicate(text, voice, rate="-5%")
                mp3_data = io.BytesIO()
                
                async for chunk in communicate.stream():
                    if self.state_manager.is_interrupted():
                        logger.info("TTS Interrupted!")
                        return
                    if chunk["type"] == "audio":
                        mp3_data.write(chunk["data"])
                        
                if self.state_manager.is_interrupted():
                    return
                    
                audio_bytes = mp3_data.getvalue()
            except Exception as e:
                logger.error(f"Failed Edge TTS: {e}. Internet may be down.")
                audio_bytes = None

        if not audio_bytes:
            # 100% Offline fallback
            logger.warning("[TTS Pipeline] Internet/APIs failed. Falling back to 100% Offline TTS (pyttsx3).")
            try:
                import pyttsx3
                from core.pipeline.state_manager import AssistantState
                engine = pyttsx3.init()
                self.state_manager.transition_to(AssistantState.SPEAKING)
                engine.say(text)
                engine.runAndWait()
                return
            except Exception as e:
                logger.error(f"Failed offline pyttsx3: {e}")
                return
            
        # Save to cache in the background
        if settings.TTS_CACHE_ENABLED and cache_path and audio_bytes:
            def save_cache():
                try:
                    with open(cache_path, "wb") as f:
                        f.write(audio_bytes)
                except Exception as e:
                    logger.error(f"Failed to save TTS cache: {e}")
            asyncio.get_running_loop().run_in_executor(None, save_cache)

        await self._play_mp3_data(audio_bytes)

    async def _play_mp3_data(self, audio_bytes):
        """Helper to play mp3 bytes using pygame"""
        import os
        os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"
        import pygame
        
        pygame.mixer.init()
        mp3_io = io.BytesIO(audio_bytes)
        try:
            pygame.mixer.music.load(mp3_io, 'mp3')
            
            # Transition to SPEAKING exactly when audio is about to play to perfectly sync lips
            from core.pipeline.state_manager import AssistantState
            self.state_manager.transition_to(AssistantState.SPEAKING)
            
            pygame.mixer.music.play()
            
            while pygame.mixer.music.get_busy():
                if self.state_manager.is_interrupted():
                    pygame.mixer.music.stop()
                    break
                await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Audio playback error: {e}")
        finally:
            pygame.mixer.quit()
