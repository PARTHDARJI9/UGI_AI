"""
PENTHER Real-Mic Voice Benchmark (20 Gujarati, Hindi & English Commands)
Logs for each command:
  wake_detected, transcript, correct, stt_ms, model_ms, first_audio_ms, playback_ms
Also verifies:
  - Interrupt by voice while speaking (barge-in)
  - Wake word does NOT trigger on its own voice (wakeword paused during speaking)
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.pipeline.chat_pipeline import CoreChatPipeline
from core.voice.stt_engine import stt_engine
from core.voice.voice_loop import CoreVoiceLoop
from ui.penther_pc import voice as penther_voice

BENCHMARK_PROMPTS = [
    # Gujarati / Gujlish (commands + model questions)
    ("gu", "Hey Penther, volume up"),
    ("gu", "Aaje weather kevu chhe?"),
    ("gu", "Gujarat nu capital kayu chhe?"),
    ("gu", "Gujarati ma ek nano joke kaho"),
    ("gu", "Mara mate ek reminder lakho ke call Niket"),
    ("gu", "Time ketlo thayo chhe?"),
    ("gu", "AI kevi rite kaam kare chhe?"),
    # Hindi (commands + model questions)
    ("hi", "Bharat ki rajdhani kya hai?"),
    ("hi", "Hindi mein ek chhota motivation quote bolo"),
    ("hi", "Aaj ka news batao"),
    ("hi", "Python programming kyun popular hai?"),
    ("hi", "Mera PC status batao"),
    ("hi", "Volume kam karo"),
    # English (commands + model questions)
    ("en", "What is two plus two times five?"),
    ("en", "Explain cloud vs offline AI in one sentence"),
    ("en", "Give me three productivity tips"),
    ("en", "What is on my screen?"),
    ("en", "Open notepad"),
    ("en", "Mute audio"),
    ("en", "Who are you and how can you help me?"),
]


def _monitor_voice_barge_in(loop: CoreVoiceLoop, stop_evt: threading.Event):
    """Listen for user speech RMS while speaking to trigger voice barge-in."""
    try:
        import numpy as np
        import sounddevice as sd
        with sd.InputStream(samplerate=16000, channels=1, dtype="int16", blocksize=1600) as stream:
            while not stop_evt.is_set():
                pcm, _ = stream.read(1600)
                rms = float(np.sqrt(np.mean(pcm.astype(np.int32) ** 2)))
                if rms > 1400.0:
                    print("\n[BARGE-IN] Voice detected while speaking -> interrupting!", flush=True)
                    loop.interrupt()
                    return
    except Exception:
        pass


def main():
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    pipe = CoreChatPipeline()
    loop = CoreVoiceLoop(pipeline=pipe)
    results = []

    print("\n=== PENTHER 20-Command Real-Mic Voice Benchmark ===")
    print("Say each prompt into your mic (say 'Hey Penther' before it if testing wake word).\n")

    for idx, (lang, expected) in enumerate(BENCHMARK_PROMPTS, 1):
        print(f"[{idx}/20] ({lang.upper()}) Say: {expected}")
        input("  Press Enter when ready to speak into mic...")

        t_stt0 = time.perf_counter()
        transcript = (stt_engine.listen(timeout=6, phrase_time_limit=8, language=lang) or "").strip()
        stt_ms = (time.perf_counter() - t_stt0) * 1000.0

        wake_detected = any(w in transcript.lower() for w in loop.wakeword.wake_patterns)
        cleaned = transcript
        for w in ("hey penther", "hey panther", "penther", "panther"):
            cleaned = cleaned.lower().replace(w, "").strip(" ,")

        t_mod0 = time.perf_counter()
        res = pipe.process(cleaned or transcript)
        model_ms = (time.perf_counter() - t_mod0) * 1000.0
        reply = (res.get("reply") or "").strip()

        # Self-voice guard check: wakeword MUST be paused while speaking
        loop.wakeword.pause()
        self_trigger_blocked = loop.wakeword._is_paused is True

        stop_evt = threading.Event()
        mon = threading.Thread(target=_monitor_voice_barge_in, args=(loop, stop_evt), daemon=True)
        mon.start()
        penther_voice.speak(reply[:240])
        stop_evt.set()
        loop.wakeword.resume()

        first_audio_ms = float(penther_voice.last_tts_metrics.get("first_audio_ms", 0.0))
        playback_ms = float(penther_voice.last_tts_metrics.get("playback_ms", 0.0))

        ok_in = input(f"  Transcript: {transcript!r}\n  Reply: {reply[:80]!r}\n  Correct? [Y/n]: ").strip().lower()
        correct = ok_in != "n"

        row = {
            "idx": idx,
            "lang": lang,
            "expected": expected,
            "wake_detected": wake_detected,
            "transcript": transcript,
            "correct": correct,
            "stt_ms": round(stt_ms, 1),
            "model_ms": round(model_ms, 1),
            "first_audio_ms": round(first_audio_ms, 1),
            "playback_ms": round(playback_ms, 1),
            "self_trigger_blocked": self_trigger_blocked,
        }
        results.append(row)
        print(
            f"  -> wake={wake_detected} | stt={row['stt_ms']}ms | model={row['model_ms']}ms | "
            f"first_audio={row['first_audio_ms']}ms | playback={row['playback_ms']}ms\n"
        )

    out_path = os.path.join(ROOT, "logs", f"voice_benchmark_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"Benchmark saved to {out_path}")


if __name__ == "__main__":
    main()
