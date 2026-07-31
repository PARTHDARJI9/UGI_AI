import io
import time
import wave
import threading
import sounddevice as sd
import numpy as np
from logs.logger import logger
from core.pipeline.state_manager import AssistantState

class StreamingSTT:
    def __init__(self, state_manager, audio_queue):
        self.state_manager = state_manager
        self.audio_queue = audio_queue
        
        self.model = None
        
        # Optimize recognizer constants for fast VAD (Voice Activity Detection)
        self.energy_threshold = 100 # Lowered from 400 to catch quieter voices
        self.pause_threshold = 0.8 # Stop listening after 0.8s of silence
        self.rate = 16000
        self.chunk = 2048
        
        # Lazy load whisper in a background thread so UI boots instantly
        threading.Thread(target=self._load_model, daemon=True).start()
        
    def _load_model(self):
        from core.utils.startup_profiler import profiler
        profiler.start("Whisper STT Model Loading")
        logger.info("[STT Pipeline] Using Primary STT Engine: Whisper (Local)")
        logger.info("Lazy loading Whisper tiny model into RAM...")
        from faster_whisper import WhisperModel
        # CPU int8 optimization for Intel i3 and limit threads to reduce 100% CPU usage
        self.model = WhisperModel("tiny", device="cpu", compute_type="int8", cpu_threads=1)
        logger.info("Whisper model loaded successfully.")
        profiler.stop("Whisper STT Model Loading")

    def listen_and_transcribe(self, timeout=5, phrase_time_limit=15) -> str:
        """Listens until silence is detected using sounddevice VAD, then transcribes rapidly."""
        if self.state_manager.is_interrupted():
            return ""

        logger.info("Listening (VAD Active)...")
        recorded_frames = []
        is_recording = False
        silence_frames = 0
        start_time = time.time()
        
        try:
            with sd.InputStream(samplerate=self.rate, channels=1, dtype='int16') as stream:
                while True:
                    if self.state_manager.is_interrupted():
                        return ""
                    
                    if time.time() - start_time > phrase_time_limit:
                        break
                        
                    data, overflowed = stream.read(self.chunk)
                    audio_chunk = data.flatten()
                    
                    # Calculate energy (RMS)
                    # Convert to float32 to prevent overflow during square
                    rms = np.sqrt(np.mean(np.square(audio_chunk.astype(np.float32))))
                    
                    if rms > self.energy_threshold:
                        is_recording = True
                        silence_frames = 0
                        
                    if is_recording:
                        recorded_frames.append(audio_chunk)
                        if rms <= self.energy_threshold:
                            silence_frames += 1
                            
                        # Stop if silence limit reached
                        if silence_frames > int(self.rate / self.chunk * self.pause_threshold):
                            break
                    else:
                        if time.time() - start_time > timeout:
                            logger.warning("Listening timed out (No speech detected).")
                            return ""
                            
            if not recorded_frames or self.state_manager.is_interrupted():
                return ""
                
            # Convert to WAV in memory
            audio_data = np.concatenate(recorded_frames)
            wav_io = io.BytesIO()
            with wave.open(wav_io, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2) # 16-bit
                wf.setframerate(self.rate)
                wf.writeframes(audio_data.tobytes())
            
            wav_io.seek(0)
            
            # If triggered immediately on boot, wait for model to finish loading
            if not self.model:
                logger.warning("Whisper model still loading in background. Waiting...")
                while not self.model and not self.state_manager.is_interrupted():
                    time.sleep(0.1)
            
            if self.state_manager.is_interrupted():
                return ""
            
            # --- VOICE BIOMETRICS VERIFICATION ---
            from config.settings import settings
            import os
            enable_biometrics = os.getenv("ENABLE_VOICE_BIOMETRICS", "False").lower() in ("true", "1", "yes")
            if enable_biometrics:
                logger.info("Voice Biometrics is ENABLED. Verifying speaker...")
                from core.voice.voice_biometrics import VoiceAuthenticator
                auth = VoiceAuthenticator.get_instance()
                auth.load_model()
                is_owner = auth.verify_audio(wav_io)
                if not is_owner:
                    logger.warning("Voice Biometrics rejected the audio.")
                    return "[VOICE_REJECTED]"
                # Reset seek again just in case
                wav_io.seek(0)
            
            logger.info("Transcribing audio...")
            segments, info = self.model.transcribe(wav_io, beam_size=1)
            
            transcription = "".join([segment.text for segment in segments]).strip()
            logger.info(f"Transcription: {transcription}")
            
            # Filter common Whisper hallucinations on silence/noise
            hallucinations = ["thank you.", "thank you", "thanks.", "thanks", "bye.", "bye", "you.", "you", "hello.", "hello", ".", ""]
            if transcription.lower() in hallucinations:
                logger.info(f"Filtered STT Hallucination: '{transcription}'")
                return ""
            
            return transcription
            
        except Exception as e:
            logger.error(f"Error in STT: {e}")
            return ""

    def stop(self):
        """Unload model from RAM."""
        if self.model:
            del self.model
            self.model = None
            logger.info("Whisper model unloaded from RAM.")
