import math
import random
import time
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtGui import QPainter, QRadialGradient, QColor

class HolographicOrb(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        
        self.state = "IDLE"
        self.persona = "NORMAL"
        self.voice_amplitude = 0.0
        
        self.angle_x = 0.0
        self.angle_y = 0.0
        self.orb_scale = 1.0
        self.target_orb_scale = 1.0
        
        # Pre-generate 3D unit sphere points for the particles (kano)
        self.particles = []
        num_particles = 100 # Optimized particle count for lightweight, smooth rendering
        for _ in range(num_particles):
            theta = random.uniform(0, 2 * math.pi)
            phi = math.acos(random.uniform(-1, 1))
            
            x = math.sin(phi) * math.cos(theta)
            y = math.sin(phi) * math.sin(theta)
            z = math.cos(phi)
            
            self.particles.append((x, y, z))

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_frame)
        self.timer.setInterval(33) # 30 FPS for silky-smooth, low-CPU rendering
        
    def showEvent(self, event):
        super().showEvent(event)
        if not self.timer.isActive():
            self.timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        if self.timer.isActive():
            self.timer.stop()

    def set_state(self, state_name):
        if self.state != state_name:
            self.state = state_name
            if self.isVisible():
                self.update()
            
    def set_persona(self, persona_name):
        if self.persona != persona_name:
            self.persona = persona_name
            if self.isVisible():
                self.update()
        
    def update_frame(self):
        if not self.isVisible():
            return
            
        # Rotate sphere continuously
        self.angle_x += 0.005
        self.angle_y += 0.006
        
        # Audio reactivity scale logic - matches the dashboard functionality perfectly
        if self.state == "SPEAKING" or self.voice_amplitude > 0.0:
            self.target_orb_scale = 1.0 + (self.voice_amplitude * 0.7)
        else:
            self.target_orb_scale = 1.0 + (math.sin(time.time() * 2) * 0.03) # Smooth idle breathing
            
        # Smooth interpolation to make movements soft
        self.orb_scale += (self.target_orb_scale - self.orb_scale) * 0.15
        
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        width = self.width()
        height = self.height()
        center = QPointF(width / 2, height / 2 - 20)
        
        # Soft, eye-friendly theme colors (NO harsh whites or blinding brightness)
        if self.persona == "STEALTH":
            r, g, b = 130, 80, 180
        elif self.persona == "DEVELOPER":
            r, g, b = 80, 220, 120
        elif self.persona == "FOCUS":
            r, g, b = 250, 180, 80
        elif self.persona == "ALERT":
            r, g, b = 250, 90, 90
        else:
            r, g, b = 50, 180, 255 # Calming UI Blue
            
        if self.state == "LISTENING":
            r, g, b = 80, 250, 180
        elif self.state == "THINKING":
            r, g, b = 200, 120, 250
        elif self.state == "SPEAKING":
            r, g, b = 80, 180, 255
        elif self.state == "INTERRUPTED":
            r, g, b = 250, 80, 80

        base_radius = 80 * self.orb_scale

        # 1. Very subtle inner glow (soothing, not blinding)
        grad = QRadialGradient(center, base_radius * 1.2)
        grad.setColorAt(0, QColor(r, g, b, 40)) 
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        painter.setBrush(grad)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(center, base_radius * 1.2, base_radius * 1.2)

        # 2. Render 3D Sphere Particles ("Kano")
        fov = 300
        cos_y = math.cos(self.angle_y)
        sin_y = math.sin(self.angle_y)
        cos_x = math.cos(self.angle_x)
        sin_x = math.sin(self.angle_x)

        painter.setPen(Qt.NoPen)
        
        for px, py, pz in self.particles:
            x = px * base_radius
            y = py * base_radius
            z = pz * base_radius
            
            # Particle expansion jitter based on live voice audio
            if self.voice_amplitude > 0.05:
                # Add random outward offset scaled by voice
                offset = random.uniform(0, 1) * self.voice_amplitude * 20
                x += px * offset
                y += py * offset
                z += pz * offset
            
            # 3D Rotations
            x1 = x * cos_y - z * sin_y
            z1 = z * cos_y + x * sin_y
            
            y2 = y * cos_x - z1 * sin_x
            z2 = z1 * cos_x + y * sin_x
            
            # 3D to 2D Screen Projection
            scale = fov / (fov + z2 + 100)
            screen_x = center.x() + x1 * scale
            screen_y = center.y() + y2 * scale
            
            # Size and Opacity based on depth (z2)
            p_size = max(0.5, ((z2 + 150) / 100) * 1.2)
            
            # Fade out particles in the back to create depth
            alpha_ratio = max(0.1, min(1.0, (z2 + 100) / 200))
            alpha = int(255 * alpha_ratio * 0.8) # Cap at 80% opacity for softness
            
            painter.setBrush(QColor(r, g, b, alpha))
            painter.drawEllipse(QPointF(screen_x, screen_y), p_size, p_size)

        painter.end()
