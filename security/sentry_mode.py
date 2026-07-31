import cv2
import threading
import time
import os
import ctypes
from datetime import datetime
from logs.logger import logger

class SentryManager:
    _instance = None
    _is_running = False
    _thread = None
    _state = "PRESENT"
    _last_seen_time = time.time()
    
    # Configuration
    AWAY_TIMEOUT = 30 # Seconds without face to consider user "AWAY"

    @classmethod
    def start(cls):
        if cls._is_running:
            return
            
        # Ensure intruders directory exists
        if not os.path.exists("intruders"):
            os.makedirs("intruders")
            
        logger.info("Starting Auto-Sentry Mode...")
        cls._is_running = True
        cls._state = "PRESENT"
        cls._last_seen_time = time.time()
        cls._thread = threading.Thread(target=cls._monitor_loop, daemon=True)
        cls._thread.start()

    @classmethod
    def stop(cls):
        if not cls._is_running:
            return
        logger.info("Stopping Sentry Mode...")
        cls._is_running = False
        if cls._thread:
            cls._thread.join(timeout=2.0)

    @classmethod
    def _monitor_loop(cls):
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            logger.error("Could not open webcam for Sentry Mode.")
            cls._is_running = False
            return

        logger.info("Sentry Mode Active. Monitoring camera...")
        
        while cls._is_running:
            ret, frame = cap.read()
            if not ret:
                time.sleep(1)
                continue
                
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.3, 5)
            
            current_time = time.time()
            
            if len(faces) > 0:
                if cls._state == "AWAY":
                    # Intruder detected!
                    logger.warning("Intruder Alert! Face detected while AWAY.")
                    cls._handle_intruder(frame)
                    # Reset state so it doesn't keep triggering every second
                    cls._state = "PRESENT"
                    cls._last_seen_time = current_time
                else:
                    # Normal presence
                    cls._last_seen_time = current_time
            else:
                # No face detected
                if cls._state == "PRESENT" and (current_time - cls._last_seen_time > cls.AWAY_TIMEOUT):
                    logger.info("User away for 30 seconds. Activating secure AWAY mode.")
                    cls._state = "AWAY"
                
            time.sleep(1) # Check every 1 second
            
        cap.release()
        logger.info("Sentry Mode camera released.")

    @classmethod
    def _handle_intruder(cls, frame):
        # Save photo
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"intruders/intruder_{timestamp}.jpg"
        cv2.imwrite(filename, frame)
        logger.info(f"Intruder photo saved to {filename}")
        
        # Trigger alarm
        cls._trigger_alarm()
        
        # AI Vision Description
        threading.Thread(target=cls._describe_intruder, args=(frame, filename), daemon=True).start()
        
        # Lock Windows (Win+L)
        logger.info("Locking Windows workstation...")
        ctypes.windll.user32.LockWorkStation()

    @classmethod
    def _describe_intruder(cls, frame, filename):
        try:
            import base64
            from core.ai_engine.ai_engine import AIBrain
            from memory.db_manager import db
            import asyncio
            
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            img_b64 = "data:image/jpeg;base64," + base64.b64encode(buffer).decode('utf-8')
            
            brain = AIBrain()
            if brain.client:
                logger.info("Sending intruder photo to AI Vision for description...")
                messages = [
                    {"role": "system", "content": "You are a security AI. Describe the person in this image concisely."},
                    {"role": "user", "content": [
                        {"type": "text", "text": "Describe the intruder."},
                        {"type": "image_url", "image_url": {"url": img_b64}}
                    ]}
                ]
                
                async def fetch_desc():
                    resp = await brain.client.chat.completions.create(
                        model="gpt-4o-mini",
                        messages=messages,
                        max_tokens=150
                    )
                    return resp.choices[0].message.content
                
                description = asyncio.run(fetch_desc())
                logger.warning(f"Intruder Description: {description}")
                
                # Save to Memory Notes
                db.save_note(f"Intruder Alert - {datetime.now().strftime('%H:%M:%S')}", f"Photo: {filename}\nDescription: {description}")
                
                # Send Mobile Alert via Telegram
                cls._send_telegram_alert(filename, description)
        except Exception as e:
            logger.error(f"Failed to describe intruder: {e}")

    @classmethod
    def _trigger_alarm(cls):
        import pyttsx3
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)
            
            # Speak the message 3 times
            for _ in range(3):
                engine.say("Enemy tamara PC saame chhe. Enemy tamara PC saame chhe.")
                
            engine.runAndWait()
        except Exception as e:
            logger.error(f"Failed to play alarm TTS: {e}")

    @classmethod
    def _send_telegram_alert(cls, photo_path, description):
        try:
            import requests
            from config.settings import settings
            import os
            
            token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
            chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
            
            if not token or not chat_id or token == "YOUR_BOT_TOKEN":
                logger.warning("Telegram Bot Token or Chat ID not configured. Skipping mobile alert.")
                return
                
            url = f"https://api.telegram.org/bot{token}/sendPhoto"
            
            with open(photo_path, "rb") as photo:
                payload = {"chat_id": chat_id, "caption": f"🚨 **INTRUDER ALERT!** 🚨\n\n{description}"}
                files = {"photo": photo}
                response = requests.post(url, data=payload, files=files)
                
            if response.status_code == 200:
                logger.info("Successfully sent intruder alert to Mobile via Telegram.")
            else:
                logger.error(f"Failed to send Telegram alert: {response.text}")
                
        except Exception as e:
            logger.error(f"Error sending Telegram alert: {e}")

