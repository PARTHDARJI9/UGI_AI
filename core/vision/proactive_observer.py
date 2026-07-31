import threading
import time
import asyncio
from logs.logger import logger
from core.vision.screen_reader import screen_reader

class ProactiveObserver:
    def __init__(self, pipeline_manager, interval=60):
        self.pipeline = pipeline_manager
        self.interval = interval
        self.running = False
        self._thread = None
        
    def start(self):
        if self.running: return
        self.running = True
        self._thread = threading.Thread(target=self._observe_loop, daemon=True, name="ProactiveObserverThread")
        self._thread.start()
        logger.info(f"Proactive Screen Observer started (Interval: {self.interval}s).")
        
    def stop(self):
        self.running = False
        
    def _observe_loop(self):
        # Initial sleep so it doesn't run immediately on boot
        time.sleep(15) 
        
        while self.running:
            try:
                # 1. Read screen text
                screen_text = screen_reader.analyze_screen()
                
                # Check if it failed
                if not screen_text or screen_text == "Nothing readable on screen." or "Error:" in screen_text[:20]:
                    pass
                else:
                    # 2. Check for keywords quickly to avoid calling LLM for nothing
                    text_lower = screen_text.lower()
                    keywords = [
                        "error:", "exception:", "traceback (most recent call last):", 
                        "fatal error", "404 not found", "cannot find module", 
                        "internal server error", "unhandled promise rejection",
                        "syntaxerror:", "typeerror:", "valueerror:"
                    ]
                    
                    if any(kw in text_lower for kw in keywords):
                        logger.info("Proactive Observer noticed a potential error on screen. Consulting AI Brain...")
                        
                        # Check if assistant is currently busy, don't interrupt if it is
                        from core.pipeline.state_manager import AssistantState
                        if self.pipeline.state_manager.current_state == AssistantState.IDLE:
                            
                            # 3. Consult AI Brain
                            # We don't save this to db history to avoid cluttering chat memory with screenshots
                            prompt = f"System Proactive Trigger: The user has the following error on their screen right now:\n\n{screen_text[:1500]}\n\nAct as a proactive AI assistant. Briefly state what you see and politely ask if you should search for a solution or help them fix it. Speak in Gujarati (Latin script). Keep it short."
                            
                            if hasattr(self.pipeline, 'brain'):
                                # Use client directly to avoid saving to DB if possible, or just use generate_response
                                reply = asyncio.run(self.pipeline.brain.generate_response(prompt))
                                
                                if reply:
                                    logger.info(f"Proactive Action Triggered! AI says: {reply}")
                                    # 4. Speak it
                                    self.pipeline.state_manager.transition_to(AssistantState.SPEAKING)
                                    if self.pipeline.ui and hasattr(self.pipeline.ui, 'subtitle_label'):
                                        self.pipeline.ui.subtitle_label.setText(f"[Proactive]\n{reply}")
                                    
                                    asyncio.run(self.pipeline.tts.speak(reply))
                                    self.pipeline.state_manager.transition_to(AssistantState.IDLE)
                                    
                                    # Sleep extra long after a proactive trigger so we don't spam the user
                                    time.sleep(300) 
            except Exception as e:
                logger.error(f"Proactive Observer Error: {e}")
                
            # Wait for next interval
            time.sleep(self.interval)
