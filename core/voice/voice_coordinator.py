import enum
from logs.logger import logger
from core.wakeword.wakeword_engine import WakeWordEngine
from core.voice.stt_engine import stt_engine
from core.orchestration.event_bus import event_bus

class VoiceState(enum.Enum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    PROCESSING = "PROCESSING"
    THINKING = "THINKING"
    SPEAKING = "SPEAKING"
    ERROR = "ERROR"

class VoiceCoordinator:
    def __init__(self):
        self.wakeword = WakeWordEngine()
        self.state = VoiceState.IDLE
        
        # Subscribe to TTS events to pause wake word when speaking
        event_bus.subscribe("ai_response_generated", self._on_ai_speaking_start)
        # Assuming TTSEngine could broadcast a finished event, or we use a heuristic.
        # For now, we will handle it cleanly.

    def _set_state(self, new_state: VoiceState):
        logger.info(f"[VoiceCoordinator] State Transition: {self.state.name} -> {new_state.name}")
        self.state = new_state
        # Future UI can subscribe to this event bus broadcast
        event_bus.publish("voice_state_changed", {"state": new_state.name})

    def start(self):
        logger.info("[VoiceCoordinator] Connecting Wake Word to STT Engine...")
        self.wakeword.start_listening(self.on_wake_word_detected)
        self._set_state(VoiceState.IDLE)
        
    def on_wake_word_detected(self):
        """Called when 'Hey Jarvis' is heard."""
        if self.state == VoiceState.SPEAKING:
            logger.info("[VoiceCoordinator] Wake word ignored while speaking.")
            return
            
        self._set_state(VoiceState.LISTENING)
        logger.info("[VoiceCoordinator] 🔔 WAKE WORD DETECTED! Handing over to STT...")
        
        try:
            import pygame
            import os
            pygame.mixer.init()
            sound_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "ding.wav")
            if os.path.exists(sound_path):
                pygame.mixer.music.load(sound_path)
                pygame.mixer.music.play()
        except Exception as e:
            logger.warning(f"[VoiceCoordinator] Could not play ding sound: {e}")
        
        # Start continuous listening.
        stt_engine.listen_continuously(self.on_command_recognized)
        
    def on_command_recognized(self, text: str):
        """Called when STT recognizes a full sentence."""
        self._set_state(VoiceState.PROCESSING)
        logger.info(f"[VoiceCoordinator] Routing voice command to Orchestrator: {text}")
        
        # Broadcast to Admin Panel Dashboard
        try:
            from admin_panel.server import manager
            import json
            import asyncio
            
            async def send_ws():
                await manager.broadcast(json.dumps({
                    "type": "voice_transcript",
                    "text": text
                }))
                
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(send_ws())
            except RuntimeError:
                pass
        except Exception as e:
            logger.warning(f"[VoiceCoordinator] Failed to broadcast STT: {e}")
        
        self._set_state(VoiceState.THINKING)
        
        # Route to Orchestrator for execution
        from core.orchestrator import orchestrator
        orchestrator.process_input(text, source="voice")

    async def _on_ai_speaking_start(self, details: dict):
        """When AI starts generating a response, assume we will speak."""
        self._set_state(VoiceState.SPEAKING)
        self.wakeword.pause()
        
        # Reset to IDLE after a delay based on TTS completion.
        # This is a naive heuristic for now. A better way is hooking into TTS engine finish event.
        # We will handle it fully when TTS supports it, for now we will resume wake word.
        import asyncio
        await asyncio.sleep(5)
        self.wakeword.resume()
        self._set_state(VoiceState.IDLE)

voice_coordinator = VoiceCoordinator()
