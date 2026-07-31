import os
import cv2
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QPainter, QImage, QColor

class DigitalHumanVideoEngine(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        
        self.assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
        
        # Cache for decoded frames to save CPU
        self.video_cache = {
            "IDLE": [],
            "LISTENING": [],
            "SPEAKING": [],
            "THINKING": []
        }
        
        self.load_video("IDLE", "idle.mp4")
        self.load_video("LISTENING", "listening.mp4", fallback="IDLE")
        self.load_video("SPEAKING", "speaking.mp4", fallback="IDLE")
        self.load_video("THINKING", "thinking.mp4", fallback="IDLE")
        
        self.state = "IDLE"
        self.current_frame_index = 0
        self.voice_amplitude = 0.0
        
        # Playback timer (~30 FPS)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(33)

    def load_video(self, state_name, filename, fallback=None):
        path = os.path.join(self.assets_dir, filename)
        if not os.path.exists(path) and fallback:
            self.video_cache[state_name] = self.video_cache[fallback]
            return
            
        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            print(f"Warning: Could not load {filename}")
            if fallback:
                self.video_cache[state_name] = self.video_cache[fallback]
            return
            
        frames = []
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Convert OpenCV BGR to QImage format
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = frame_rgb.shape
            bytes_per_line = ch * w
            
            qimg = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888).copy()
            frames.append(qimg)
            
        cap.release()
        if frames:
            self.video_cache[state_name] = frames
            
    def set_state(self, state_name):
        if state_name != self.state:
            self.state = state_name
            self.current_frame_index = 0
            
    def update_frame(self):
        frames = self.video_cache.get(self.state, [])
        if not frames:
            return
            
        # Lip-Sync Pseudo-Animation
        # If speaking, we only advance the video frame if the AI is actually producing sound (voice_amplitude > 0.1)
        # This gives a Wav2Lip style effect on a pre-rendered speaking loop
        if self.state == "SPEAKING":
            if self.voice_amplitude > 0.1:
                self.current_frame_index = (self.current_frame_index + 1) % len(frames)
            # If amplitude is 0, freeze on the current frame (mouth mostly closed in good video loops)
        else:
            self.current_frame_index = (self.current_frame_index + 1) % len(frames)
            
        self.update()

    def paintEvent(self, event):
        frames = self.video_cache.get(self.state, [])
        if not frames:
            painter = QPainter(self)
            painter.fillRect(self.rect(), QColor(20, 20, 20))
            painter.setPen(Qt.white)
            painter.drawText(self.rect(), Qt.AlignCenter, "No Video Asset Found")
            painter.end()
            return
            
        current_img = frames[self.current_frame_index]
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        
        # Keep Aspect Ratio (Simulate Video Call Crop)
        w = self.width()
        h = (current_img.height() / current_img.width()) * w
        if h < self.height():
            h = self.height()
            w = (current_img.width() / current_img.height()) * h
            
        x = (self.width() - w) / 2
        y = (self.height() - h) / 2
        
        target_rect = QRectF(x, y, w, h)
        painter.drawImage(target_rect, current_img)
        painter.end()
