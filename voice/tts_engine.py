"""
Compatibility wrapper for voice.tts_engine.
Consolidated into core.voice.tts_engine.
"""
from core.voice.tts_engine import (
    SentenceBuffer,
    StreamingTTS,
    TTSEngine,
    tts_engine,
)

__all__ = [
    "SentenceBuffer",
    "StreamingTTS",
    "TTSEngine",
    "tts_engine",
]
