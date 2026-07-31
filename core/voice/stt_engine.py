import os
import json
import time
import math
import struct
import threading
import sounddevice as sd
from typing import Callable, Optional
from logs.logger import logger

class STTEngine:
    def __init__(self, model_path: str = "models/vosk-model-small-en-us-0.15"):
        self.model_path = model_path
        self.model = None
        self.recognizer = None
        self._is_listening = False
        self._thread: Optional[threading.Thread] = None
        
        # Audio Config
        self.samplerate = 16000
        self.blocksize = 8000
        
        # Noise Filter Config
        self.noise_threshold = 100 # RMS threshold
        self.silence_limit = 5.0   # 5 seconds of silence stops listening

    def _load_model(self):
        try:
            from vosk import Model, KaldiRecognizer
            if not os.path.exists(self.model_path):
                logger.warning(f"[STTEngine] Model not found at {self.model_path}. Please download Vosk model.")
                return False
                
            logger.info("[STTEngine] Loading Vosk Offline Model...")
            self.model = Model(self.model_path)
            self.recognizer = KaldiRecognizer(self.model, self.samplerate)
            logger.info("[STTEngine] Vosk STT Ready.")
            return True
        except Exception as e:
            logger.error(f"[STTEngine] Failed to load model: {e}")
            return False

    def _calculate_rms(self, audio_data: bytes) -> float:
        """Simple Noise Filter (RMS Calculation)."""
        count = len(audio_data) / 2
        format = "%dh" % (count)
        shorts = struct.unpack(format, audio_data)
        sum_squares = 0.0
        for sample in shorts:
            n = sample * (1.0 / 32768.0)
            sum_squares += n * n
        return math.sqrt(sum_squares / count) * 32768.0

    def listen_continuously(self, callback: Callable[[str], None]):
        """Continuous listening loop after Wake Word triggers."""
        if not self.model and not self._load_model():
            return
            
        self._is_listening = True
        logger.info("[STTEngine] 🎤 Continuous Listening Started...")
        
        last_voice_time = time.time()
        
        try:
            with sd.RawInputStream(samplerate=self.samplerate, blocksize=self.blocksize, dtype='int16',
                                channels=1) as stream:
                while self._is_listening:
                    data, _ = stream.read(self.blocksize)
                    audio_bytes = bytes(data)
                    
                    rms = self._calculate_rms(audio_bytes)
                    if rms < self.noise_threshold:
                        # Noise Gate: Drop frame if too quiet
                        if time.time() - last_voice_time > self.silence_limit:
                            logger.info("[STTEngine] Silence detected. Stopping continuous listen.")
                            break
                        continue
                        
                    last_voice_time = time.time()
                    
                    if self.recognizer.AcceptWaveform(audio_bytes):
                        result = json.loads(self.recognizer.Result())
                        text = result.get("text", "").strip()
                        if text:
                            logger.info(f"[STTEngine] 🗣️ Command Recognized: '{text}'")
                            callback(text)
                            
        except Exception as e:
            logger.error(f"[STTEngine] Error in listening loop: {e}")
            
        self._is_listening = False

stt_engine = STTEngine()
