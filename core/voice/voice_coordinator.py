from logs.logger import logger
from core.wakeword.wakeword_engine import WakeWordEngine
from core.voice.stt_engine import stt_engine
from core.intent_engine.engine import intent_engine

class VoiceCoordinator:
    def __init__(self):
        self.wakeword = WakeWordEngine()
        
    def start(self):
        logger.info("[VoiceCoordinator] Connecting Wake Word to STT Engine...")
        self.wakeword.start_listening(self.on_wake_word_detected)
        
    def on_wake_word_detected(self):
        """Called when 'Hey Jarvis' is heard."""
        logger.info("[VoiceCoordinator] 🔔 WAKE WORD DETECTED! Handing over to STT...")
        
        # In a real scenario, we might play a 'bleep' sound here
        
        # Start continuous listening. STT Engine will block until silence.
        stt_engine.listen_continuously(self.on_command_recognized)
        
    def on_command_recognized(self, text: str):
        """Called when Vosk recognizes a full sentence."""
        logger.info(f"[VoiceCoordinator] Routing voice command to Intent Engine: {text}")
        
        # Route to Intent Engine for execution
        # (Since Intent Engine requires async context, we create a task)
        import asyncio
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(intent_engine.process_intent(text))
        except RuntimeError:
            asyncio.run(intent_engine.process_intent(text))

voice_coordinator = VoiceCoordinator()
