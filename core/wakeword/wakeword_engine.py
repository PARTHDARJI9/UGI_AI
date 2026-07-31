import os
import threading
import sounddevice as sd
import numpy as np
import asyncio
from typing import Callable, Optional
from config.settings import settings
from logs.logger import logger

class WakeWordEngine:
    def __init__(self):
        self.model = None
        self.audio_stream: Optional[sd.InputStream] = None
        
        self._is_listening = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._model_ready = threading.Event()

        # Lazy load openwakeword to prevent blocking the UI
        threading.Thread(target=self._load_model, daemon=True).start()

    def _load_model(self):
        try:
            import logging
            root_logger = logging.getLogger()
            old_level = root_logger.getEffectiveLevel()
            root_logger.setLevel(logging.ERROR)
            import openwakeword
            from openwakeword.model import Model
            root_logger.setLevel(old_level)
            logger.info("Downloading/Loading OpenWakeWord models in background...")
            openwakeword.utils.download_models()
            self.model = Model(wakeword_models=["hey_jarvis"])
            logger.info("OpenWakeWord engine initialized successfully (Model: hey_jarvis).")
            self._model_ready.set()
        except Exception as e:
            logger.error(f"Failed to initialize OpenWakeWord: {e}")
            self._model_ready.set() # Release wait even on error

    def start_listening(self, callback: Callable):
        """Starts the background audio stream safely in a thread."""
        with self._lock:
            if self._is_listening:
                return
            
            self._is_listening = True

        self._thread = threading.Thread(target=self._listen_loop, args=(callback,), daemon=True, name="WakeWordThread")
        self._thread.start()
        logger.info("Background wake word listening thread started.")

    def _listen_loop(self, callback: Callable):
        """Continuous low-CPU audio stream handler using sounddevice."""
        logger.info("Waiting for OpenWakeWord model to load before starting stream...")
        self._model_ready.wait()
        
        if not self.model:
            logger.error("Cannot start listening: OpenWakeWord not initialized.")
            self._is_listening = False
            return

        FORMAT = 'int16'
        CHANNELS = 1
        RATE = 16000
        CHUNK = 1280
        NOISE_GATE_RMS = 50  # Quiet threshold to save CPU

        while self._is_listening:
            try:
                self.audio_stream = sd.InputStream(
                    samplerate=RATE,
                    channels=CHANNELS,
                    dtype=FORMAT,
                    blocksize=CHUNK
                )
                self.audio_stream.start()

                while self._is_listening:
                    pcm, overflowed = self.audio_stream.read(CHUNK)
                    flattened = pcm.flatten()
                    
                    # Noise gating is removed because openwakeword relies on continuous audio context
                    rms = np.sqrt(np.mean(np.square(flattened.astype(np.float32))))
                    
                    # Predict returns a dict with model names and scores
                    prediction = self.model.predict(flattened)
                    
                    # Check if the score exceeds the threshold
                    for mdl_name, score in prediction.items():
                        if score > 0.50:
                            logger.info(f"Wake word detected! Score: {score:.3f} RMS: {rms:.1f}")
                            # Reset model state after detection to avoid continuous triggering
                            self.model.reset()
                            if asyncio.iscoroutinefunction(callback):
                                asyncio.run(callback())
                            else:
                                callback()
                                
            except Exception as e:
                logger.error(f"Microphone error in wake word loop: {e}. Retrying in 2 seconds...")
                if self.audio_stream:
                    try:
                        self.audio_stream.stop()
                        self.audio_stream.close()
                    except:
                        pass
                import time
                time.sleep(2)
        
        # Ensure cleanup if exited cleanly
        self.stop()

    def stop(self):
        """Thread-safe cleanup of all audio stream resources."""
        with self._lock:
            if not self._is_listening:
                return
            self._is_listening = False

        try:
            if self.audio_stream:
                self.audio_stream.stop()
                self.audio_stream.close()
                self.audio_stream = None
        except Exception as e:
            logger.error(f"Error during audio stream cleanup: {e}")
            
    def __del__(self):
        self.stop()
