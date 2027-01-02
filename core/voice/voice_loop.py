"""
Timed Voice Loop using existing core/wakeword and core/voice:
wake word -> Gujarati/English STT (stt_engine) -> CoreChatPipeline -> spoken reply.
Logs exact per-stage duration (ms) for latency optimization.
"""

from __future__ import annotations

import re
import threading
import time
from typing import Callable

from core.pipeline.chat_pipeline import CoreChatPipeline
from core.voice.stt_engine import stt_engine
from core.wakeword.wakeword_engine import WakeWordEngine
from logs.logger import logger


class CoreVoiceLoop:
    """Connects WakeWordEngine -> STTEngine -> CoreChatPipeline -> TTS with per-stage timing."""

    def __init__(
        self,
        pipeline: CoreChatPipeline,
        on_state: Callable[[str], None] | None = None,
        on_turn: Callable[[str, str], None] | None = None,
        on_lipsync: Callable[[str, float], None] | None = None,
        on_lipsync_stop: Callable[[], None] | None = None,
        speak_fn: Callable[[str], None] | None = None,
    ):
        self.pipeline = pipeline
        self.wakeword = WakeWordEngine()
        self.on_state = on_state or (lambda _s: None)
        self.on_turn = on_turn or (lambda _u, _a: None)
        self.on_lipsync = on_lipsync or (lambda _t, _d: None)
        self.on_lipsync_stop = on_lipsync_stop or (lambda: None)
        self.voice_service = None
        self.speak_fn = speak_fn or self._default_speak
        self.running = False
        self._busy = threading.Lock()
        self._interrupted = threading.Event()
        self.last_timings: dict[str, float] = {}

    def stop_speaking(self):
        self._interrupted.set()
        if self.voice_service is not None:
            try:
                self.voice_service.stop()
            except Exception:
                pass
        else:
            try:
                from ui.penther_pc import voice as penther_voice
                penther_voice.stop()
            except Exception:
                pass

    def interrupt(self):
        """Interrupt ongoing speech immediately (barge-in)."""
        self.stop_speaking()
        self.on_lipsync_stop()
        self.on_state("idle")

    def start(self):
        if self.running:
            return
        self.running = True
        self.on_state("idle")
        self.wakeword.start_listening(self._on_wake)
        logger.info("[VoiceLoop] Wake-word loop started (state=idle).")

    def stop(self):
        self.running = False
        try:
            self.wakeword.stop_listening()
        except Exception:
            pass
        self.on_state("idle")
        logger.info("[VoiceLoop] Wake-word loop stopped.")

    def _on_wake(self):
        if not self.running:
            return
        threading.Thread(target=self.run_once, daemon=True).start()

    @staticmethod
    def _is_stop_phrase(text: str) -> bool:
        clean = re.sub(r"[.!?,\s]+", " ", (text or "").lower()).strip()
        return clean in ("bas", "bye", "chup", "chup thav", "bandh kar", "stop", "બસ", "બાય", "ચૂપ")

    def run_once(self, stt_callable: Callable[[], str] | None = None, follow_up_callable: Callable[[], str] | None = None) -> dict:
        """Wake word once -> 8s follow-up conversation until silent or 'bas/bye/chup'. Blocks self-echo."""
        if not self._busy.acquire(blocking=False):
            return {}
        t_start = time.perf_counter()
        self._interrupted.clear()
        self.stop_speaking()
        self._interrupted.clear()
        try:
            self.wakeword.pause()
            self.wakeword.play_acknowledgment_tone()

            turn_idx = 0
            while True:
                if turn_idx > 0 and stt_callable is not None and follow_up_callable is None:
                    break
                # 1. LISTENING (Gemini Audio STT)
                self.on_state("listening")
                t_stt0 = time.perf_counter()
                if turn_idx == 0:
                    transcript = (stt_callable() if stt_callable is not None else stt_engine.listen(timeout=6, phrase_time_limit=8)) or ""
                elif follow_up_callable is not None:
                    transcript = follow_up_callable() or ""
                else:
                    transcript = stt_engine.listen(timeout=8, phrase_time_limit=8) or ""
                transcript = transcript.strip()
                stt_ms = (time.perf_counter() - t_stt0) * 1000.0

                if not transcript:
                    if turn_idx == 0:
                        total_ms = (time.perf_counter() - t_start) * 1000.0
                        self.last_timings = {"stt_ms": round(stt_ms, 1), "understand_ms": 0.0, "action_ms": 0.0, "brain_ms": 0.0, "tts_ms": 0.0, "total_ms": round(total_ms, 1)}
                        logger.info(f"[VoiceLoop] No speech | STT={stt_ms:.1f}ms | total={total_ms:.1f}ms")
                    break

                if self._is_stop_phrase(transcript):
                    logger.info(f"[VoiceLoop] Stop phrase '{transcript}' received; ending conversation.")
                    break

                # 2. THINKING (Brain)
                self.on_state("thinking")
                t_brain0 = time.perf_counter()
                res = self.pipeline.process(transcript)
                reply = (res.get("reply") or "").strip()
                brain_ms = (time.perf_counter() - t_brain0) * 1000.0
                timings = res.get("timings") or {}
                understand_ms = float(timings.get("understand_ms", brain_ms))
                action_ms = float(timings.get("action_ms", 0.0))

                self.on_turn(transcript, reply)

                # 3. SPEAKING (TTS; wakeword remains paused so Panther never hears herself)
                self.on_state("speaking")
                t_tts0 = time.perf_counter()
                first_audio_ms = 0.0
                playback_ms = 0.0
                if reply and not self._interrupted.is_set():
                    dur = max(1.0, min(15.0, len(reply) / 14.0))
                    self.on_lipsync(reply[:480], dur)
                    import re as _re
                    sentences = [s.strip() for s in _re.split(r"(?<=[.!?।])\s+", reply[:480]) if s.strip()] or [reply[:480]]
                    for sent in sentences:
                        if self._interrupted.is_set():
                            break
                        self.speak_fn(sent)
                    try:
                        from ui.penther_pc import voice as penther_voice
                        first_audio_ms = float(penther_voice.last_tts_metrics.get("first_audio_ms", 0.0))
                        playback_ms = float(penther_voice.last_tts_metrics.get("playback_ms", 0.0))
                    except Exception:
                        pass
                    self.on_lipsync_stop()
                tts_ms = (time.perf_counter() - t_tts0) * 1000.0
                if first_audio_ms == 0.0 and tts_ms > 0:
                    first_audio_ms = tts_ms

                total_ms = (time.perf_counter() - t_start) * 1000.0
                self.last_timings = {
                    "stt_ms": round(stt_ms, 1),
                    "understand_ms": round(understand_ms, 1),
                    "action_ms": round(action_ms, 1),
                    "brain_ms": round(brain_ms, 1),
                    "first_audio_ms": round(first_audio_ms, 1),
                    "playback_ms": round(playback_ms, 1),
                    "tts_ms": round(tts_ms, 1),
                    "total_ms": round(total_ms, 1),
                }
                logger.info(
                    f"[VoiceLoop] TIMING | STT={stt_ms:.1f}ms | Brain={brain_ms:.1f}ms | TTS={tts_ms:.1f}ms | total={total_ms:.1f}ms"
                )
                # Cooldown so speaker echo decays before 8s follow-up listening
                time.sleep(0.35)
                turn_idx += 1

            self.on_state("idle")
            return self.last_timings
        finally:
            try:
                if self.running:
                    self.wakeword.resume()
            except Exception:
                pass
            self._busy.release()

    @staticmethod
    def _default_speak(text: str):
        try:
            from ui.penther_pc import voice as penther_voice
            penther_voice.speak(text)
        except Exception:
            pass
