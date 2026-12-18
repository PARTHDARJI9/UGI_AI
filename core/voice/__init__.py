"""
UGI AI - Unified Voice System Architecture
Provides Speech-to-Text (STT), Text-to-Speech (TTS), Voice Biometrics,
Voice Coordination, and Wake Word detection.
"""

from core.voice.stt_engine import stt_engine
from core.voice.tts_engine import tts_engine, TTSEngine, StreamingTTS, SentenceBuffer
from core.voice.voice_coordinator import voice_coordinator, VoiceCoordinator
from core.voice.voice_biometrics import VoiceAuthenticator

__all__ = [
    "stt_engine",
    "tts_engine",
    "TTSEngine",
    "StreamingTTS",
    "SentenceBuffer",
    "voice_coordinator",
    "VoiceCoordinator",
    "VoiceAuthenticator",
]

