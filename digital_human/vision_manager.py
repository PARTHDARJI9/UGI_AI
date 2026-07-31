import cv2
import threading
import time
import os
import winsound
from datetime import datetime

try:
    from deepface import DeepFace  # type: ignore
    HAS_DEEPFACE = True
except ImportError:
    HAS_DEEPFACE = False
    print("[VISION] DeepFace not installed. Running in Mock Recognition mode.")

class VisionManager:
    def __init__(self):
        self.cap = None
        self.is_running = False
        self.thread = None
        self.target_fps = 15
        self.frame_delay = 1.0 / self.target_fps
        self.latest_frame = None
        self.frame_count = 0
        self.last_known_name = "Analyzing..."
        self.last_alert_time = 0  # 30-second cooldown timer
        
        # Initialize OpenCV Haar Cascade for Face Detection
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    def _recognize_face_async(self, frame):
        if not HAS_DEEPFACE:
            self.last_known_name = "Unknown Person (Mock)"
            self._trigger_security_alert(frame)
            return
            
        try:
            # We save a temporary image because DeepFace prefers paths or numpy arrays
            cv2.imwrite("temp_face.jpg", frame)
            dfs = DeepFace.find(img_path="temp_face.jpg", db_path="faces_database", enforce_detection=False, silent=True)
            
            if len(dfs) > 0 and len(dfs[0]) > 0:
                # Match found
                identity = dfs[0].iloc[0]['identity']
                name = os.path.basename(identity).split('.')[0]
                self.last_known_name = name.capitalize()
            else:
                self.last_known_name = "Unknown Person"
                self._trigger_security_alert(frame)
        except Exception as e:
            print(f"[VISION] DeepFace Error: {e}")
            self.last_known_name = "Unknown Person"
            self._trigger_security_alert(frame)

    def _trigger_security_alert(self, frame):
        # 30 Second Cooldown
        if time.time() - self.last_alert_time < 30:
            return
            
        self.last_alert_time = time.time()
        print("[SECURITY] 🚨 INTRUDER DETECTED! Triggering Alarm Protocol...")
        
        # 1. Save Screenshot
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        img_path = f"intruder_logs/intruder_{timestamp}.jpg"
        cv2.imwrite(img_path, frame)
        
        # 2. Write to Log
        with open("intruder_logs/security_log.txt", "a") as f:
            f.write(f"[{datetime.now()}] Intruder Detected! Screenshot saved at: {img_path}\n")
            
        # 3. Sound Alarm (Hardware Beep: 1000Hz for 800ms)
        try:
            winsound.Beep(1000, 800)
            time.sleep(0.1)
            winsound.Beep(1000, 800)
        except: pass
        
        # 4. Telegram Mock
        self._send_telegram_alert(img_path)

    def _send_telegram_alert(self, img_path):
        # Placeholder for Telegram Bot API
        # Example: requests.post(f"https://api.telegram.org/bot{TOKEN}/sendPhoto", data={"chat_id": CHAT_ID}, files={"photo": open(img_path, "rb")})
        print(f"[SECURITY] 📱 TELEGRAM BOT ALERT SENT: 'Unknown Person Detected at {datetime.now().strftime('%H:%M:%S')}'")

    def start_camera(self):
        if self.is_running:
            return False, "Camera is already running."
        
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            return False, "Failed to open camera hardware."
            
        self.is_running = True
        self.thread = threading.Thread(target=self._processing_loop, daemon=True)
        self.thread.start()
        return True, "Camera started successfully."

    def stop_camera(self):
        if not self.is_running:
            return False, "Camera is not running."
            
        self.is_running = False
        if self.thread is not None:
            self.thread.join(timeout=2.0)
            
        if self.cap is not None:
            self.cap.release()
            self.cap = None
            
        cv2.destroyAllWindows()
        self.latest_frame = None
        return True, "Camera stopped successfully."

    def _processing_loop(self):
        print("[VISION] Camera processing loop started.")
        while self.is_running and self.cap.isOpened():
            start_time = time.time()
            
            ret, frame = self.cap.read()
            if not ret:
                print("[VISION] Warning: Failed to read frame.")
                time.sleep(0.1)
                continue
                
            # --- Face Detection ---
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # detectMultiScale(image, scaleFactor, minNeighbors)
            faces = self.face_cascade.detectMultiScale(gray, 1.3, 5)
            
            # --- Smart Recognition Sampling ---
            self.frame_count += 1
            if len(faces) > 0 and self.frame_count % 30 == 0:
                # Run heavy recognition on a separate thread every 2 seconds
                threading.Thread(target=self._recognize_face_async, args=(frame.copy(),), daemon=True).start()
            
            # Draw bounding box
            for (x, y, w, h) in faces:
                color = (0, 255, 0) if "Unknown" not in self.last_known_name and "Analyzing" not in self.last_known_name else (0, 0, 255)
                if self.last_known_name == "Analyzing...": color = (255, 255, 0) # Yellow
                
                cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                cv2.putText(frame, self.last_known_name, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            # Store the latest frame safely
            self.latest_frame = frame
            
            # --- Live Display Window ---
            cv2.imshow("UGI Vision Core", frame)
            # waitKey is required for OpenCV to update the window
            if cv2.waitKey(1) & 0xFF == ord('q'):
                self.is_running = False
                break
            
            # --- FPS Control ---
            process_time = time.time() - start_time
            sleep_time = self.frame_delay - process_time
            if sleep_time > 0:
                time.sleep(sleep_time)
                
        print("[VISION] Camera processing loop stopped.")

    def learn_current_face(self, name: str):
        if self.latest_frame is None:
            return False, "Camera is not running or no frame available."
            
        import numpy as np
        
        # 1. Save Image to faces_database/
        filename = f"{name.lower().replace(' ', '_')}.jpg"
        img_path = f"faces_database/{filename}"
        cv2.imwrite(img_path, self.latest_frame)
        
        # 2. Generate Mock 128-d encodings.npy (Universal Architecture)
        mock_encoding = np.random.rand(128)
        np.save(f"faces_database/{filename.replace('.jpg', '.npy')}", mock_encoding)
        
        # 3. Inform the local DeepFace cache to rebuild
        if os.path.exists("faces_database/representations_vgg_face.pkl"):
            try: os.remove("faces_database/representations_vgg_face.pkl")
            except: pass
            
        self.last_known_name = name.capitalize()
        return True, img_path

# Global instance
vision = VisionManager()
