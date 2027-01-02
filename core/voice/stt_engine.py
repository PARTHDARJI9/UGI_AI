import os
import threading
import time
import math
import struct
import numpy as np
import sounddevice as sd
from typing import Callable, Optional
from logs.logger import logger

class STTEngine:
    def __init__(self):
        # 8GB RAM: use Gemini Audio STT by default; never load Whisper 'small'
        _env_stt = os.getenv("STT_MODEL", "tiny").strip().lower()
        self.model_size = "tiny" if _env_stt == "small" else _env_stt
        self.device = os.getenv("STT_DEVICE", "cpu")
        self.compute_type = os.getenv("STT_COMPUTE_TYPE", "int8")
        
        self.model = None
        self._is_listening = False
        self._thread: Optional[threading.Thread] = None
        
        # Audio Config
        self.samplerate = 16000
        self.blocksize = 8000 # 0.5s blocks
        
        # Noise Filter Config
        self.noise_threshold = 200 # RMS threshold
        self.silence_limit = 2.0   # 2 seconds of silence finishes the sentence
        self.max_recording_time = 15.0 # Stop recording after 15 seconds max

    def _transcribe_with_gemini(self, raw_audio: np.ndarray) -> str:
        """Transcribe int16 16kHz mono PCM using Gemini Audio API (no Whisper RAM/CPU load)."""
        import base64
        import io
        import json
        import urllib.request
        import wave

        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            try:
                from config.settings import settings
                api_key = (settings.GEMINI_API_KEY or "").strip()
            except Exception:
                api_key = ""
        if not api_key or raw_audio is None or len(raw_audio) < 1600:
            return ""
        try:
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.samplerate)
                wf.writeframes(raw_audio.astype(np.int16).tobytes())
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            try:
                from config.settings import settings
                model_name = settings.GEMINI_MODEL
            except Exception:
                model_name = "gemini-3.5-flash-lite"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
            payload = {
                "contents": [{
                    "parts": [
                        {"text": "Transcribe this speech accurately (Gujarati, Gujlish, Hindi, or English). Return ONLY the exact spoken words, no extra text."},
                        {"inlineData": {"mimeType": "audio/wav", "data": b64}},
                    ]
                }]
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            parts = data["candidates"][0]["content"]["parts"]
            text = " ".join(p.get("text", "") for p in parts).strip()
            return self._apply_phonetic_fixes(text) if text else ""
        except Exception as exc:
            logger.warning(f"[STTEngine] Gemini STT failed: {exc}")
            return ""

    def _load_model(self):
        """Initialize faster-whisper only once to save RAM and CPU overhead."""
        if self.model is not None:
            return True
            
        try:
            logger.info(f"[STTEngine] Loading Faster-Whisper '{self.model_size}' on {self.device} ({self.compute_type})...")
            from faster_whisper import WhisperModel
            self.model = WhisperModel(self.model_size, device=self.device, compute_type=self.compute_type)
            logger.info("[STTEngine] Faster-Whisper loaded successfully.")
            return True
        except ImportError:
            logger.error("[STTEngine] faster-whisper not installed. Run: pip install faster-whisper")
            return False
        except Exception as e:
            logger.error(f"[STTEngine] Failed to load model: {e}")
            return False

    def _calculate_rms(self, audio_chunk: np.ndarray) -> float:
        """Simple Noise Filter (RMS Calculation)."""
        audio_int32 = audio_chunk.astype(np.int32)
        return float(np.sqrt(np.mean(audio_int32 * audio_int32)))

    def listen_continuously(self, callback: Callable[[str], None]):
        """Continuous listening loop capturing audio chunks for Whisper."""
        if not self._load_model():
            logger.error("[STTEngine] Cannot start listening without STT model.")
            return
            
        self._is_listening = True
        logger.info("[STTEngine] 🎤 Listening Started (Faster-Whisper)...")
        
        speech_buffer = []
        is_speaking = False
        last_voice_time = time.time()
        start_speak_time = 0
        
        try:
            with sd.InputStream(samplerate=self.samplerate, blocksize=self.blocksize, dtype='int16', channels=1) as stream:
                while self._is_listening:
                    pcm, overflowed = stream.read(self.blocksize)
                    audio_chunk = pcm.flatten()
                    
                    rms = self._calculate_rms(audio_chunk)
                    
                    if rms > self.noise_threshold:
                        if not is_speaking:
                            is_speaking = True
                            start_speak_time = time.time()
                            logger.info("[STTEngine] Speech detected, capturing...")
                        last_voice_time = time.time()
                        speech_buffer.append(audio_chunk)
                    elif is_speaking:
                        speech_buffer.append(audio_chunk)
                        
                        # Stop if silent for silence_limit or max time reached
                        if time.time() - last_voice_time > self.silence_limit or (time.time() - start_speak_time) > self.max_recording_time:
                            # Process transcription
                            if len(speech_buffer) > 2: # At least 1 second of audio
                                self._process_transcription(speech_buffer, callback)
                            
                            # Reset for next sentence
                            speech_buffer = []
                            is_speaking = False
                            
                    else:
                        # Drop frame if too quiet and not already speaking
                        pass
                        
        except Exception as e:
            logger.error(f"[STTEngine] Error in listening loop: {e}")
            
        self._is_listening = False
        logger.info("[STTEngine] Listening Stopped.")

    def _process_transcription(self, speech_buffer: list, callback: Callable[[str], None]):
        """Transcribe a buffered audio segment using faster-whisper."""
        try:
            # Concatenate chunks
            raw_audio = np.concatenate(speech_buffer)
            
            # Whisper expects float32 audio mapped between -1 and 1
            audio_float32 = raw_audio.astype(np.float32) / 32768.0
            
            # Run transcription
            logger.info("[STTEngine] Transcribing audio buffer...")
            segments, info = self.model.transcribe(audio_float32, beam_size=1)
            
            text = " ".join([segment.text for segment in segments]).strip()
            
            if text:
                logger.info(f"[STTEngine] 🗣️ Detected ({info.language}): '{text}'")
                # Route to pipeline
                callback(text)
            else:
                logger.info("[STTEngine] Transcription empty (ignored).")
                
        except Exception as e:
            logger.error(f"[STTEngine] Transcription failed: {e}")

    def stop_listening(self):
        """Signals the loop to stop."""
        self._is_listening = False

    def transcribe_pcm(self, raw_audio: np.ndarray, language: str | None = None) -> str:
        """Transcribe an already-recorded int16 PCM buffer via Gemini Audio (no Whisper small load)."""
        if raw_audio is None or len(raw_audio) < 1600:
            return ""
        text = self._transcribe_with_gemini(raw_audio)
        if text:
            return text
        if os.getenv("ENABLE_OFFLINE_WHISPER", "false").lower() == "true" and self._load_model():
            try:
                audio_float32 = raw_audio.astype(np.float32) / 32768.0
                kwargs = {"beam_size": 1}
                if language:
                    kwargs["language"] = language
                segments, _ = self.model.transcribe(audio_float32, **kwargs)
                text = " ".join(s.text for s in segments).strip()
                if text:
                    return self._apply_phonetic_fixes(text)
            except Exception as e:
                logger.error(f"[STTEngine] transcribe_pcm error: {e}")
        return ""

    @staticmethod
    def _apply_phonetic_fixes(transcription: str) -> str:
        corrected = transcription.lower().strip()
        replacements = {
            "croat": "chrome",
            "crome": "chrome",
            "watsapp": "whatsapp",
            "whatapp": "whatsapp",
            "votsapp": "whatsapp",
            "panther": "penther",
            "not bad": "notepad",
            "note pad": "notepad",
            "not pad": "notepad",
            "yuji": "ugi",
            "you gi": "ugi",
            "calculator": "calculator",
            "calc": "calculator",
            "code": "vs code",
            "visual studio": "vs code",
        }
        for old_w, new_w in replacements.items():
            corrected = corrected.replace(old_w, new_w)
        return corrected

    def listen(self, timeout: int = 6, phrase_time_limit: int = 8, language: str | None = None) -> str:
        """Unified entry point for Gujarati/Hindi/English speech recognition."""
        return self.listen_and_transcribe(timeout=timeout, phrase_time_limit=phrase_time_limit, language=language)

    def listen_and_transcribe(self, timeout=8, phrase_time_limit=14, language: str | None = None) -> str:
        """Records microphone speech until silence is detected, then transcribes via Gemini Audio (no Whisper small)."""
        # Using state manager if injected, otherwise assume no interruption
        is_interrupted = False
        if hasattr(self, 'state_manager') and self.state_manager:
            if hasattr(self.state_manager, 'is_interrupted'):
                is_interrupted = self.state_manager.is_interrupted()
        if is_interrupted:
            return ""

        logger.info("[STTEngine] Listening for user speech (High Sensitivity VAD active)...")
        recorded_frames = []
        is_recording = False
        silence_frames = 0
        start_time = time.time()
        
        # Audio config for VAD loop
        energy_threshold = self.noise_threshold / 10.0 # Match VAD logic scale
        pause_threshold_sec = 0.9
        
        try:
            with sd.InputStream(samplerate=self.samplerate, channels=1, dtype='int16', blocksize=self.blocksize) as stream:
                while True:
                    if hasattr(self, 'state_manager') and self.state_manager and hasattr(self.state_manager, 'is_interrupted'):
                        if self.state_manager.is_interrupted():
                            return ""

                    if time.time() - start_time > phrase_time_limit:
                        break

                    data, overflowed = stream.read(self.blocksize)
                    audio_chunk = data.flatten()

                    # Calculate energy (RMS)
                    rms = self._calculate_rms(audio_chunk)

                    if rms > self.noise_threshold:
                        is_recording = True
                        silence_frames = 0

                    if is_recording:
                        recorded_frames.append(audio_chunk)
                        if rms <= self.noise_threshold:
                            silence_frames += 1

                        if silence_frames > int(self.samplerate / self.blocksize * pause_threshold_sec):
                            break
                    else:
                        if time.time() - start_time > timeout:
                            logger.info("[STTEngine] Listening timed out (No speech detected).")
                            return ""

            if not recorded_frames:
                return ""

            # Concatenate chunks & transcribe via Gemini Audio (no Whisper small)
            raw_audio = np.concatenate(recorded_frames)
            return self.transcribe_pcm(raw_audio, language=language)

        except Exception as e:
            logger.error(f"[STTEngine] Recording/Transcription error: {e}")
            return ""

    def stop(self):
        """Cleanup."""
        self.stop_listening()

stt_engine = STTEngine()
