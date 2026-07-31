import os
import math
import random
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QPainter, QPixmap, QColor, QBrush, QPen

class HologramHumanEngine(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        
        # Load the base character image
        assets_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
        self.image_path = os.path.join(assets_dir, "hologram_avatar.png")
        self.pixmap = QPixmap(self.image_path)
        
        # Core State
        self.state = "IDLE"
        self.voice_amplitude = 0.0
        
        # Animation variables
        self.phase = 0.0          # For breathing
        self.glitch_x = 0         # For thinking glitch
        self.blink_active = False # For blinking
        self.blink_timer = 0
        self.scanline_offset = 0  # For scanline effect
        
        # Render Loop (30 FPS for performance)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.start(33)
        
        # Random blink trigger
        self.blink_trigger = QTimer(self)
        self.blink_trigger.timeout.connect(self.trigger_blink)
        self.blink_trigger.start(random.randint(3000, 6000))
        
    def set_state(self, state_name):
        self.state = state_name
        
    def trigger_blink(self):
        self.blink_active = True
        self.blink_timer = 5 # 5 frames of blinking
        self.blink_trigger.start(random.randint(2000, 7000))
        
    def update_frame(self):
        # 1. Breathing (Sine wave)
        breathing_speed = 0.03
        if self.state == "LISTENING":
            breathing_speed = 0.02 # slower, attentive
        elif self.state == "SPEAKING":
            breathing_speed = 0.05 # slightly faster
            
        self.phase += breathing_speed
        if self.phase > math.pi * 2:
            self.phase -= math.pi * 2
            
        # 2. Glitch logic for THINKING
        if self.state == "THINKING":
            if random.random() < 0.1:
                self.glitch_x = random.choice([-2, 2, -4, 4])
            else:
                self.glitch_x = 0
        else:
            self.glitch_x = 0
            
        # 3. Blink countdown
        if self.blink_active:
            self.blink_timer -= 1
            if self.blink_timer <= 0:
                self.blink_active = False
                
        # 4. Scanline downward drift
        self.scanline_offset = (self.scanline_offset + 1) % 10
        
        self.update()
        
    def paintEvent(self, event):
        if self.pixmap.isNull():
            return
            
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        
        w = self.width() * 0.95
        h = (self.pixmap.height() / self.pixmap.width()) * w
        if h > self.height() * 0.95:
            h = self.height() * 0.95
            w = (self.pixmap.width() / self.pixmap.height()) * h
            
        x = (self.width() - w) / 2
        y = (self.height() - h) / 2
        
        # Apply Glitch X Offset
        x += self.glitch_x
        
        # Apply Breathing (slight vertical scaling)
        breath_scale = 1.0 + (math.sin(self.phase) * 0.02)
        y -= (h * breath_scale - h) / 2 # keep centered
        
        # Apply Jaw/Speech Stretch (only stretch lower part)
        speech_stretch = 0
        if self.state == "SPEAKING":
            speech_stretch = self.voice_amplitude * h * 0.05
            
        target_rect = QRectF(x, y, w, h * breath_scale + speech_stretch)
        
        # --- DRAW BACKGROUND AURA ---
        aura_color = QColor(0, 200, 255, 30) # Default Cyan
        if self.state == "LISTENING":
            aura_color = QColor(100, 255, 200, 60)
        elif self.state == "THINKING":
            aura_color = QColor(255, 150, 50, 40)
        elif self.state == "SPEAKING":
            aura_alpha = int(30 + self.voice_amplitude * 100)
            aura_color = QColor(0, 255, 255, min(255, aura_alpha))
            
        painter.setBrush(QBrush(aura_color))
        painter.setPen(Qt.NoPen)
        # Draw soft aura ring
        aura_radius = (w / 2) + 20 + (math.sin(self.phase * 2) * 10)
        painter.drawEllipse(QPointF(self.width()/2, self.height()/2), aura_radius, aura_radius)
        
        # --- DRAW CHARACTER ---
        painter.setOpacity(0.9 if self.glitch_x != 0 else 1.0)
        painter.drawPixmap(target_rect, self.pixmap, QRectF(self.pixmap.rect()))
        painter.setOpacity(1.0)
        
        # --- DRAW BLINK OVERLAY ---
        # Draw a translucent cyan bar over the eye region to simulate digital blinking
        if self.blink_active:
            painter.setBrush(QBrush(QColor(0, 20, 30, 200))) # Dark overlay
            eye_y = y + (h * 0.35) # Approx eye level
            eye_rect = QRectF(x, eye_y, w, h * 0.1)
            painter.drawRect(eye_rect)
            
        # --- DRAW SPEECH WAVEFORM ---
        if self.state == "SPEAKING" and self.voice_amplitude > 0.1:
            mouth_y = y + (h * 0.65) # Approx mouth level
            painter.setPen(QPen(QColor(0, 255, 255, 200), 2))
            # Draw a simple expanding cyan waveform line
            wave_w = w * 0.3 * self.voice_amplitude
            painter.drawLine(QPointF(x + w/2 - wave_w, mouth_y), QPointF(x + w/2 + wave_w, mouth_y))
            
        # --- DRAW SCANLINES ---
        painter.setPen(QPen(QColor(0, 255, 255, 15), 1))
        for line_y in range(self.scanline_offset, int(self.height()), 10):
            painter.drawLine(0, line_y, self.width(), line_y)
            
        painter.end()
