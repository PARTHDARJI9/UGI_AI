import time
import threading
from PySide6.QtCore import QObject, Signal
from logs.logger import logger
from automation.notifier import Notifier

class FaceSecurityManager(QObject):
    lock_signal = Signal()
    unlock_signal = Signal()
    
    _instance = None
    
    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        super().__init__()
        self.running = False
        self.locked = False
        self.face_cascade = None
        self.last_seen = time.time()
        self.timeout_seconds = 5 # Lock if no face seen for 5s
        self.thread = None
        
    def start(self):
        if self.running: return
        self.running = True
        self.last_seen = time.time()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()
        logger.info("Face Security Manager started.")
        
    def stop(self):
        self.running = False
        if self.locked:
            self.unlock_system()
        
    def _loop(self):
        while self.running:
            face_detected, frame_b64 = self.detect_face()
            if face_detected:
                if self.locked:
                    if time.time() - getattr(self, 'last_alert_time', 0) > 10:
                        logger.warning("INTRUDER DETECTED AT LOCKED PC!")
                        try:
                            from mobile.server import manager as mobile_manager
                            mobile_manager.sync_broadcast({"type": "intruder_alert", "image": frame_b64})
                            Notifier.send_alert("Intruder Alert!", "Someone is at your PC!", "urgent", "warning")
                        except Exception as e:
                            logger.error(f"Failed to send intruder photo: {e}")
                        self.last_alert_time = time.time()
                else:
                    self.last_seen = time.time()
            else:
                if not self.locked and (time.time() - self.last_seen > self.timeout_seconds):
                    self.lock_system()
            time.sleep(900) # Check every 15 mins to save CPU
            
    def detect_face(self):
        try:
            import cv2
            import base64
            
            if not self.face_cascade:
                self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                
            # DSHOW is faster on Windows
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not cap.isOpened(): return False, None
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
                if len(faces) > 0:
                    _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 60])
                    return True, base64.b64encode(buffer).decode('utf-8')
                return False, None
            return False, None
        except Exception as e:
            logger.error(f"Face security camera error: {e}")
            return False, None
            
    def lock_system(self):
        self.locked = True
        logger.warning("No face detected! Executing Windows Lock (Win+L).")
        Notifier.send_alert("System Locked", "UGI has locked the PC because you walked away.", "high", "lock")
        
        # Actual Windows Lock
        import os
        os.system("rundll32.exe user32.dll,LockWorkStation")
        
        # Enter Intruder Detection Mode instead of stopping
        logger.info("Entering Intruder Detection Mode...")
        self.last_alert_time = 0
        
    def unlock_system(self):
        pass
