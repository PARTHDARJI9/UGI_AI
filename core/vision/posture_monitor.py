import threading
import time
import asyncio
from logs.logger import logger
from core.vision.webcam_reader import webcam_reader
from config.settings import settings

class PostureMonitor:
    def __init__(self, pipeline_manager, interval=900):
        self.pipeline = pipeline_manager
        self.interval = interval
        self.running = False
        self._thread = None
        self.api_key = settings.OPENAI_API_KEY
        
    def start(self):
        if self.running: return
        self.running = True
        self._thread = threading.Thread(target=self._observe_loop, daemon=True, name="PostureMonitorThread")
        self._thread.start()
        logger.info(f"Posture & Health Monitor started (Interval: {self.interval}s).")
        
    def stop(self):
        self.running = False
        
    def _observe_loop(self):
        # Initial sleep so it doesn't run immediately on boot (wait 30 secs)
        time.sleep(30) 
        
        while self.running:
            try:
                # Check if assistant is currently busy, don't interrupt if it is
                from core.pipeline.state_manager import AssistantState
                if self.pipeline.state_manager.current_state == AssistantState.IDLE:
                    
                    logger.info("Posture Monitor: Waking up to check posture...")
                    # 1. Grab webcam frame
                    img_b64 = webcam_reader.capture_frame()
                    
                    if "Error" not in img_b64 and self.api_key:
                        logger.info("Posture Monitor: Frame captured. Analyzing posture via OpenAI...")
                        
                        prompt = (
                            "You are a health monitor AI. Look at this image of a person at their computer. "
                            "Are they slouching badly, sitting with a very poor posture, or sitting way too close to the screen? "
                            "If their posture is clearly bad, reply with a short, friendly, 1-line Gujarati reminder to sit straight or take a break (e.g. 'થોડા સીધા બેસો, નહીંતર કમર દુખશે'). "
                            "If no person is visible, or if the posture looks generally okay, ONLY reply with the exact word: OK."
                        )
                        
                        import openai
                        client = openai.OpenAI(api_key=self.api_key)
                        
                        resp = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=[
                                {
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": prompt},
                                        {"type": "image_url", "image_url": {"url": img_b64}}
                                    ]
                                }
                            ],
                            max_tokens=100,
                            temperature=0.4
                        )
                        
                        reply = resp.choices[0].message.content.strip()
                        
                        if reply and reply.upper() != "OK":
                            logger.info(f"Posture Alert Triggered! AI says: {reply}")
                            # 2. Speak it proactively
                            self.pipeline.state_manager.transition_to(AssistantState.SPEAKING)
                            if self.pipeline.ui and hasattr(self.pipeline.ui, 'subtitle_label'):
                                self.pipeline.ui.subtitle_label.setText(f"[Health & Posture]\n{reply}")
                            
                            asyncio.run(self.pipeline.tts.speak(f"[Emotion: Serious] {reply}"))
                            self.pipeline.state_manager.transition_to(AssistantState.IDLE)
                            
            except Exception as e:
                logger.error(f"Posture Monitor Error: {e}")
                
            # Wait for next interval
            time.sleep(self.interval)
