import math
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QRadialGradient

class OrbIndicator(QWidget):
    def __init__(self):
        super().__init__()
        # 120x120 is enough for a small Face-ID style orb
        self.setFixedSize(120, 120)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.angle = 0
        self.state = "IDLE"
        self.pulse = 0
        self.pulse_dir = 1
        
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.update_animation)
        
    def position_top_center(self):
        screen = self.screen().availableGeometry()
        x = screen.center().x() - (self.width() // 2)
        y = screen.top() + 20  # 20px from the top
        self.move(x, y)
        
    def show_orb(self):
        self.position_top_center()
        self.anim_timer.start(16)  # ~60 FPS
        self.show()
        
    def hide_orb(self):
        self.anim_timer.stop()
        self.hide()
        
    def set_state(self, new_state):
        # Convert enum to string if needed
        state_name = new_state.name if hasattr(new_state, 'name') else str(new_state)
        self.state = state_name
        
        if state_name == "IDLE":
            self.hide_orb()
        else:
            if self.isHidden():
                self.show_orb()

    def update_animation(self):
        # Rotation
        if self.state == "LISTENING":
            self.angle = (self.angle + 8) % 360
        elif self.state == "THINKING":
            self.angle = (self.angle + 4) % 360
        elif self.state == "SPEAKING":
            self.angle = (self.angle + 2) % 360
            
        # Pulsing effect
        self.pulse += 0.05 * self.pulse_dir
        if self.pulse > 1.0:
            self.pulse = 1.0
            self.pulse_dir = -1
        elif self.pulse < 0.0:
            self.pulse = 0.0
            self.pulse_dir = 1
            
        self.update()  # Trigger repaint

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        width = self.width()
        height = self.height()
        center = QPointF(width / 2, height / 2)
        base_radius = 40 + int(6 * self.pulse)  # Slightly larger, breathing
        
        # 1. Define colors based on state
        if self.state == "LISTENING":
            # Siri Listening (Rich multi-colors)
            colors = [QColor(0, 255, 170), QColor(40, 100, 255), QColor(255, 50, 150), QColor(0, 200, 255)]
        elif self.state == "THINKING":
            # Siri Thinking (Warm, deep colors)
            colors = [QColor(255, 100, 0), QColor(255, 0, 100), QColor(200, 200, 0), QColor(255, 150, 0)]
        elif self.state == "SPEAKING":
            # Siri Speaking (Bright energetic colors)
            colors = [QColor(0, 255, 255), QColor(255, 0, 255), QColor(100, 100, 255), QColor(0, 255, 150)]
        else:
            colors = [QColor(100, 100, 100)] * 4
            
        # 2. Draw Soft Dark Base
        bg_grad = QRadialGradient(center, base_radius + 15)
        bg_grad.setColorAt(0.0, QColor(10, 10, 15, 200))
        bg_grad.setColorAt(0.6, QColor(10, 10, 15, 150))
        bg_grad.setColorAt(1.0, QColor(10, 10, 15, 0))
        painter.setBrush(bg_grad)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(center, base_radius + 15, base_radius + 15)
        
        # 3. Draw Fluid Swirling Blobs (No sharp clipping mask)
        painter.setCompositionMode(QPainter.CompositionMode_Screen)
        num_blobs = len(colors)
        time_t = self.angle / 10.0  # smooth time variable
        
        for i in range(num_blobs):
            # Complex Lissajous motion for organic, fluid movement
            offset_x = math.sin(time_t + (i * 1.5)) * (base_radius * 0.45)
            offset_y = math.cos(time_t * 1.2 + (i * 2.0)) * (base_radius * 0.45)
            
            blob_center = QPointF(center.x() + offset_x, center.y() + offset_y)
            blob_radius = base_radius * 1.2  # Larger radius for smooth blur
            
            grad = QRadialGradient(blob_center, blob_radius)
            
            # Core bright spot
            c1 = QColor(colors[i])
            c1.setAlpha(255) 
            grad.setColorAt(0, c1)
            
            # Mid soft fade
            c2 = QColor(colors[i])
            c2.setAlpha(120)
            grad.setColorAt(0.5, c2)
            
            # Edge transparent
            c3 = QColor(colors[i])
            c3.setAlpha(0)
            grad.setColorAt(1, c3)
            
            painter.setBrush(grad)
            painter.drawEllipse(blob_center, blob_radius, blob_radius)

        # 4. Soft Center Core Highlight (Removes the sharp outline)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
        core_grad = QRadialGradient(center, base_radius * 0.5)
        core_grad.setColorAt(0, QColor(255, 255, 255, 100))
        core_grad.setColorAt(1, QColor(255, 255, 255, 0))
        painter.setBrush(core_grad)
        painter.drawEllipse(center, base_radius * 0.5, base_radius * 0.5)
        
        painter.end()
