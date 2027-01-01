import os
import sys
import time
import wave
import threading
import sounddevice as sd
import numpy as np
import asyncio
from typing import Callable, Optional
from logs.logger import logger

class WakeWordEngine:
    """
    Ultra-Sensitive, High-Accuracy Wake Word Engine with Auto-Gain Normalization.
    Reliably detects user voice on laptop/headset microphones without missed triggers.
    """
    def __init__(self):
        self._is_listening = False
        self._is_paused = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self.last_trigger_time = 0
        self.rate = 16000
        self.chunk = 1600

        # Wake keywords and phonetic representations from config
        from config.settings import settings
        
        # SAPI phonetic variations to improve detection reliability
        phonetic_map = {
            "ugi": ["ugi", "yuji", "you gi", "a yuji", "yugi", "u g i", "u.g.i", "yogi"],
            "hey ugi": ["hey ugi", "hello ugi", "hi ugi", "ok ugi", "are ugi", "arre ugi", "hey yogi"],
            "jarvis": ["jarvis", "a jarvis", "jarvis sun"],
            "penther": ["penther", "panther", "panthar", "panter", "hey penther", "hey panther", "hey panthar", "ok penther", "પેન્થર", "હે પેન્થર"],
        }

        self.wake_patterns = list(phonetic_map["penther"])
        for word in settings.WAKE_WORDS:
            self.wake_patterns.append(word)
            if word in phonetic_map:
                self.wake_patterns.extend(phonetic_map[word])
        
        # Deduplicate
        self.wake_patterns = list(set(self.wake_patterns))

    def pause(self):
        """Temporarily pauses listening so STT or audio playback has exclusive mic access."""
        self._is_paused = True
        logger.debug("[WakeWordEngine] Paused.")

    def resume(self):
        """Resumes active wake-word listening."""
        self._is_paused = False
        logger.debug("[WakeWordEngine] Resumed.")

    def play_acknowledgment_tone(self):
        """Plays an instant acoustic feedback sound when wake word is detected."""
        def _play():
            try:
                import winsound
                winsound.Beep(1300, 80)
                winsound.Beep(1750, 100)
            except Exception:
                try:
                    if os.path.exists("ding.wav"):
                        import pygame
                        if not pygame.mixer.get_init():
                            pygame.mixer.init()
                        pygame.mixer.Sound("ding.wav").play()
                except Exception:
                    pass
        threading.Thread(target=_play, daemon=True).start()

    def start_listening(self, callback: Callable):
        """Starts the background audio stream safely in a thread."""
        with self._lock:
            if self._is_listening:
                return
            self._is_listening = True
            self._is_paused = False

        self._thread = threading.Thread(
            target=self._listen_loop,
            args=(callback,),
            daemon=True,
            name="WakeWordThread"
        )
        self._thread.start()
        logger.info("[WakeWordEngine] Active and listening for 'Hey UGI' / 'Hey Jarvis'.")

    def _listen_loop(self, callback: Callable):
        """Continuous low-CPU audio stream handler using sounddevice."""
        ambient_rms = 30.0
        speech_buffer = []
        is_speaking = False
        silence_chunks = 0
        consecutive_errors = 0

        while self._is_listening:
            if self._is_paused:
                time.sleep(0.05)
                continue

            try:
                with sd.InputStream(samplerate=self.rate, channels=1, dtype='int16', blocksize=self.chunk) as stream:
                    if not getattr(sys.stdout, "closed", False):
                        logger.info("[WakeWordEngine] Microphone audio stream opened successfully.")
                    while self._is_listening and not self._is_paused:
                        pcm, overflowed = stream.read(self.chunk)
                        consecutive_errors = 0
                        audio_chunk = pcm.flatten()

                        # Fast integer-based RMS calculation to reduce CPU usage
                        audio_int32 = audio_chunk.astype(np.int32)
                        rms = float(np.sqrt(np.mean(audio_int32 * audio_int32)))

                        if not is_speaking and rms < 200:
                            ambient_rms = 0.95 * ambient_rms + 0.05 * rms

                        # Highly sensitive threshold for soft or distant speaking
                        threshold = max(25.0, ambient_rms * 1.4)

                        if rms > threshold:
                            is_speaking = True
                            silence_chunks = 0
                            speech_buffer.append(audio_chunk)
                        elif is_speaking:
                            speech_buffer.append(audio_chunk)
                            silence_chunks += 1

                            # When speech ends (0.35s pause or 2.5s max phrase length)
                            if silence_chunks > int(self.rate / self.chunk * 0.35) or len(speech_buffer) > int(self.rate / self.chunk * 2.5):
                                total_chunks = len(speech_buffer)
                                if total_chunks >= int(self.rate / self.chunk * 0.25) and (time.time() - self.last_trigger_time > 1.8):
                                    raw_audio = np.concatenate(speech_buffer)
                                    matched_kw = self._evaluate_wake_audio(raw_audio)
                                    if matched_kw:
                                        self.last_trigger_time = time.time()
                                        logger.info(f"[WakeWord MATCH] '{matched_kw}' verified! Awakening UGI...")
                                        self.play_acknowledgment_tone()
                                        self._dispatch_callback(callback)

                                speech_buffer = []
                                is_speaking = False
                                silence_chunks = 0

            except Exception as e:
                consecutive_errors += 1
                delay = min(16.0, 2.0 * (2 ** min(consecutive_errors - 1, 3)))
                if consecutive_errors == 1 and self._is_listening and not getattr(sys.stdout, "closed", False):
                    try:
                        logger.error(f"[WakeWordEngine] Microphone stream unavailable ({e}). Retrying with backoff.")
                    except ValueError:
                        pass
                time.sleep(delay)

    def _evaluate_wake_audio(self, raw_audio_pcm: np.ndarray) -> Optional[str]:
        """Auto-amplifies and transcribes the audio burst to check for wake words."""
        try:
            # Auto-Gain Normalization for clear recognition
            max_amp = np.max(np.abs(raw_audio_pcm))
            if 0 < max_amp < 18000:
                gain = 25000.0 / max_amp
                raw_audio_pcm = np.clip(raw_audio_pcm * gain, -32768, 32767).astype(np.int16)

            import tempfile
            fd, temp_wav = tempfile.mkstemp(suffix=".wav")
            os.close(fd)
            with wave.open(temp_wav, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.rate)
                wf.writeframes(raw_audio_pcm.tobytes())

            text = self._transcribe_file_inproc(temp_wav)
            try:
                if os.path.exists(temp_wav):
                    os.remove(temp_wav)
            except Exception:
                pass

            if not text:
                return None

            text_clean = text.lower().strip()
            logger.debug(f"[WakeWord VAD Audio Transcribed]: '{text_clean}'")

            for kw in self.wake_patterns:
                if kw in text_clean or text_clean.startswith(kw):
                    return kw

            return None
        except Exception as e:
            logger.error(f"[WakeWordEngine] Evaluation error: {e}")
            return None

    def _transcribe_file_inproc(self, wav_path: str) -> str:
        """Fast in-process SAPI transcription for short audio snippets."""
        file_stream = None
        co_init = False
        try:
            import pythoncom
            import win32com.client

            pythoncom.CoInitialize()
            co_init = True
            recognizer = win32com.client.Dispatch("SAPI.SpInprocRecognizer")
            context = recognizer.CreateRecoContext()
            grammar = context.CreateGrammar()
            grammar.DictationSetState(1)

            file_stream = win32com.client.Dispatch("SAPI.SpFileStream")
            file_stream.Open(wav_path, 0, False)
            recognizer.AudioInputStream = file_stream

            transcribed = []
            done_event = threading.Event()

            class _Handler:
                def OnRecognition(self, StreamNumber, StreamPosition, RecognitionType, Result):
                    try:
                        res_obj = win32com.client.Dispatch(Result)
                        text = res_obj.PhraseInfo.GetText()
                        if text:
                            transcribed.append(text)
                            done_event.set()
                    except Exception:
                        pass

            listener = win32com.client.WithEvents(context, _Handler)

            start = time.time()
            while not done_event.is_set() and time.time() - start < 1.2:
                pythoncom.PumpWaitingMessages()
                time.sleep(0.01)

            return " ".join(transcribed).strip()
        except Exception:
            return ""
        finally:
            if file_stream is not None:
                try:
                    file_stream.Close()
                except Exception:
                    pass
            if co_init:
                try:
                    import pythoncom
                    pythoncom.CoUninitialize()
                except Exception:
                    pass

    def _dispatch_callback(self, callback: Callable):
        """Safely dispatches callback in background."""
        try:
            if asyncio.iscoroutinefunction(callback):
                asyncio.run(callback())
            else:
                callback()
        except Exception as e:
            logger.error(f"[WakeWordEngine] Error in callback dispatch: {e}")

    def stop(self):
        """Stops the audio stream."""
        with self._lock:
            self._is_listening = False
            self._is_paused = False

    def __del__(self):
        self.stop()
