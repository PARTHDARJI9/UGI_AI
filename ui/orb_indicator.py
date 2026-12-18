import math
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QRadialGradient

class OrbIndicator(QWidget):
    """
    Sleek, Dynamic Multi-Color Desktop Hologram Orb.
    Synchronized in real-time with the Unified AssistantState machine.
    """
    def __init__(self):
        super().__init__()
        self.setFixedSize(120, 120)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.angle = 0
        self.state = "IDLE"
        self.pulse = 0
        self.pulse_dir = 1
        
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.update_animation)
        self.anim_timer.setInterval(33) # 30 FPS lightweight rendering
        
    def position_top_center(self):
        screen = self.screen().availableGeometry()
        x = screen.center().x() - (self.width() // 2)
        y = screen.top() + 20  # 20px from the top
        self.move(x, y)
        
    def show_orb(self):
        self.position_top_center()
        if not self.anim_timer.isActive():
            self.anim_timer.start(33)
        self.show()
        
    def hide_orb(self):
        if self.anim_timer.isActive():
            self.anim_timer.stop()
        self.hide()
        
    def set_state(self, new_state):
        state_name = new_state.name if hasattr(new_state, 'name') else str(new_state)
        self.state = state_name
        # Standalone glowing orb disabled so it does not appear on startup
        self.hide_orb()

    def update_animation(self):
        # Rotation speed based on state
        if self.state in ["LISTENING", "WAKE_DETECTED"]:
            self.angle = (self.angle + 8) % 360
        elif self.state in ["PROCESSING", "THINKING"]:
            self.angle = (self.angle + 5) % 360
        elif self.state == "EXECUTING":
            self.angle = (self.angle + 10) % 360
        elif self.state == "SPEAKING":
            self.angle = (self.angle + 3) % 360
        elif self.state == "ERROR":
            self.angle = (self.angle + 2) % 360
            
        # Pulsing breathing effect
        self.pulse += 0.05 * self.pulse_dir
        if self.pulse > 1.0:
            self.pulse = 1.0
            self.pulse_dir = -1
        elif self.pulse < 0.0:
            self.pulse = 0.0
            self.pulse_dir = 1
            
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        width = self.width()
        height = self.height()
        center = QPointF(width / 2, height / 2)
        base_radius = 40 + int(6 * self.pulse)
        
        # 1. Dynamic Color Schemes based on Unified State
        if self.state in ["LISTENING", "WAKE_DETECTED"]:
            # Vibrant Cyan / Emerald Pulse (Active Listening)
            colors = [QColor(0, 255, 170), QColor(40, 100, 255), QColor(0, 230, 255), QColor(0, 200, 255)]
        elif self.state in ["HEARD", "PROCESSING", "THINKING"]:
            # Warm Amber / Purple (Cognitive Processing)
            colors = [QColor(255, 150, 0), QColor(255, 50, 100), QColor(180, 50, 255), QColor(255, 120, 0)]
        elif self.state == "EXECUTING":
            # Electric Neon Indigo (Hardware Action Execution)
            colors = [QColor(0, 255, 255), QColor(120, 0, 255), QColor(0, 150, 255), QColor(255, 255, 255)]
        elif self.state == "SPEAKING":
            # Dynamic Magenta / Cyan Waveform (Voice Output)
            colors = [QColor(0, 255, 255), QColor(255, 0, 200), QColor(100, 100, 255), QColor(0, 255, 150)]
        elif self.state == "ERROR":
            # Crimson Warning
            colors = [QColor(255, 40, 40), QColor(200, 20, 20), QColor(255, 80, 80), QColor(150, 0, 0)]
        else:
            colors = [QColor(100, 100, 100)] * 4
            
        # 2. Soft Dark Glow Base
        bg_grad = QRadialGradient(center, base_radius + 15)
        bg_grad.setColorAt(0.0, QColor(10, 10, 15, 200))
        bg_grad.setColorAt(0.6, QColor(10, 10, 15, 150))
        bg_grad.setColorAt(1.0, QColor(10, 10, 15, 0))
        painter.setBrush(bg_grad)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(center, base_radius + 15, base_radius + 15)
        
        # 3. Fluid Swirling Blobs
        painter.setCompositionMode(QPainter.CompositionMode_Screen)
        num_blobs = len(colors)
        blob_radius = 28 + int(4 * self.pulse)
        orbit_radius = 14
        
        for i in range(num_blobs):
            blob_angle = math.radians(self.angle + (i * (360 / num_blobs)))
            bx = center.x() + orbit_radius * math.cos(blob_angle)
            by = center.y() + orbit_radius * math.sin(blob_angle)
            
            grad = QRadialGradient(QPointF(bx, by), blob_radius)
            c = colors[i]
            grad.setColorAt(0.0, QColor(c.red(), c.green(), c.blue(), 230))
            grad.setColorAt(0.5, QColor(c.red(), c.green(), c.blue(), 140))
            grad.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 0))
            
            painter.setBrush(grad)
            painter.drawEllipse(QPointF(bx, by), blob_radius, blob_radius)
            
        # 4. Bright Core
        core_grad = QRadialGradient(center, 18)
        core_grad.setColorAt(0.0, QColor(255, 255, 255, 220))
        core_grad.setColorAt(0.5, QColor(255, 255, 255, 100))
        core_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.setBrush(core_grad)
        painter.drawEllipse(center, 18, 18)
