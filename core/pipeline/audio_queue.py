import asyncio
import queue
from logs.logger import logger

class AudioQueueSystem:
    def __init__(self):
        # Audio chunks from microphone to STT engine (using standard Queue for C-thread safety)
        self.stt_queue = queue.Queue(maxsize=200) 
        
        # Audio chunks from TTS engine to speaker (using standard Queue for pyaudio thread safety)
        self.tts_queue = queue.Queue(maxsize=100)

    def clear_stt(self):
        """Empties the microphone buffer."""
        while not self.stt_queue.empty():
            try:
                self.stt_queue.get_nowait()
            except queue.Empty:
                break
                
    def clear_tts(self):
        """Empties the speaker buffer (used during interrupts)."""
        while not self.tts_queue.empty():
            try:
                self.tts_queue.get_nowait()
            except queue.Empty:
                break
