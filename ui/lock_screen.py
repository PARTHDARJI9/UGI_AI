import sys
import os
import time
import math
import random
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QHBoxLayout
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QPointF
from PySide6.QtGui import QColor, QPalette, QFont, QPainter, QRadialGradient, QPen, QLinearGradient, QPolygonF

class LockScreenShield(QWidget):
    unlocked = Signal()
    
    def __init__(self):
        super().__init__()
        # Block everything and force full screen
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setWindowState(Qt.WindowFullScreen)
        self.setCursor(Qt.ArrowCursor)
        
        self.anim_time = 0.0
        self.unlocking = False
        self.scan_line_y = 0.0
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Spacer for centering vertically
        layout.addStretch(1)
        
        # Central HUD Container
        self.hud_widget = QWidget()
        hud_layout = QVBoxLayout(self.hud_widget)
        
        self.title = QLabel("NEXUS CORE")
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setStyleSheet("""
            color: #ffffff; 
            font-size: 80px; 
            font-weight: 900; 
            font-family: 'Segoe UI', Orbitron, sans-serif;
            letter-spacing: 20px;
        """)
        
        self.subtitle = QLabel("RESTRICTED SYSTEM ACCESS")
        self.subtitle.setAlignment(Qt.AlignCenter)
        self.subtitle.setStyleSheet("""
            color: #00f3ff; 
            font-size: 22px; 
            font-family: 'Segoe UI', Rajdhani, sans-serif; 
            letter-spacing: 8px;
            margin-bottom: 50px;
        """)
        
        self.status = QLabel("AWAITING AUTHORIZATION...")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setStyleSheet("color: #8d99ae; font-size: 16px; font-family: 'Segoe UI'; letter-spacing: 2px; margin-bottom: 20px;")
        
        # High-tech PIN Input (Styled as distinct glowing boxes)
        self.pin_input = QLineEdit()
        self.pin_input.setEchoMode(QLineEdit.Password)
        self.pin_input.setAlignment(Qt.AlignCenter)
        self.pin_input.setMaxLength(4)
        self.pin_input.setStyleSheet("""
            QLineEdit {
                background: rgba(0, 30, 40, 180);
                color: #00ffcc;
                font-size: 70px;
                letter-spacing: 50px;
                border: 2px solid rgba(0, 243, 255, 0.3);
                border-radius: 12px;
                padding: 15px 15px 15px 65px; /* Offset padding to center due to letter spacing */
            }
            QLineEdit:focus {
                border: 2px solid #00f3ff;
                background: rgba(0, 50, 70, 220);
            }
        """)
        self.pin_input.setFixedWidth(450)
        self.pin_input.returnPressed.connect(self.check_pin)
        
        pin_layout = QHBoxLayout()
        pin_layout.addWidget(self.pin_input, alignment=Qt.AlignCenter)
        
        hud_layout.addWidget(self.title)
        hud_layout.addWidget(self.subtitle)
        hud_layout.addWidget(self.status)
        hud_layout.addLayout(pin_layout)
        
        layout.addWidget(self.hud_widget, alignment=Qt.AlignCenter)
        layout.addStretch(1)
        
        self.setLayout(layout)
        
        self.correct_pin = "0000" # Default simple PIN
        
        # 60 FPS Background Animation Loop
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(16)
        
    def update_animation(self):
        self.anim_time += 0.03
        self.scan_line_y += 6
        if self.scan_line_y > self.height() + 50:
            self.scan_line_y = -50
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        width = self.width()
        height = self.height()
        center = QPointF(width / 2, height / 2)
        
        # 1. Dark Space/Tech Background
        painter.fillRect(0, 0, width, height, QColor(3, 4, 10))
        
        # 2. Glowing Core underneath the HUD
        core_radius = 450
        grad = QRadialGradient(center, core_radius)
        if self.unlocking:
            grad.setColorAt(0, QColor(0, 255, 150, 50))
        else:
            grad.setColorAt(0, QColor(0, 150, 255, 30))
        grad.setColorAt(1, QColor(0, 0, 0, 0))
        painter.setBrush(grad)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(center, core_radius, core_radius)
        
        # 3. Rotating NEXUS Mechanism (Rings)
        painter.translate(center)
        
        color_accent = QColor(0, 255, 150, 120) if self.unlocking else QColor(0, 243, 255, 120)
        color_faint = QColor(0, 255, 150, 40) if self.unlocking else QColor(0, 243, 255, 40)
        
        # Ring 1: Fast dashed inner ring
        painter.rotate(self.anim_time * 25)
        pen1 = QPen(color_accent, 3)
        pen1.setStyle(Qt.DashLine)
        pen1.setDashPattern([5, 8])
        painter.setPen(pen1)
        painter.drawEllipse(QPointF(0, 0), 320, 320)
        painter.rotate(-self.anim_time * 25)
        
        # Ring 2: Slow counter-rotating outer data ring
        painter.rotate(-self.anim_time * 12)
        pen2 = QPen(color_faint, 1.5)
        pen2.setStyle(Qt.DashLine)
        pen2.setDashPattern([30, 10, 5, 10])
        painter.setPen(pen2)
        painter.drawEllipse(QPointF(0, 0), 420, 420)
        painter.rotate(self.anim_time * 12)
        
        # Ring 3: Geometric AI Matrix bounds (Hexagon)
        painter.rotate(self.anim_time * 5)
        painter.setPen(QPen(QColor(255, 255, 255, 20), 1))
        hex_radius = 500
        poly = QPolygonF()
        for i in range(6):
            angle = i * (math.pi / 3)
            poly.append(QPointF(math.cos(angle) * hex_radius, math.sin(angle) * hex_radius))
        painter.drawPolygon(poly)
        painter.rotate(-self.anim_time * 5)

        painter.translate(-center.x(), -center.y())
        
        # 4. Vertical Scanning Laser Line
        laser_color = QColor(0, 255, 150, 90) if self.unlocking else QColor(0, 243, 255, 90)
        laser_grad = QLinearGradient(0, self.scan_line_y - 30, 0, self.scan_line_y + 30)
        laser_grad.setColorAt(0, QColor(0,0,0,0))
        laser_grad.setColorAt(0.5, laser_color)
        laser_grad.setColorAt(1, QColor(0,0,0,0))
        painter.fillRect(0, int(self.scan_line_y - 30), width, 60, laser_grad)
        
        # Bright center of the laser
        painter.setPen(QPen(laser_color, 2))
        painter.drawLine(0, int(self.scan_line_y), width, int(self.scan_line_y))
        
        painter.end()

    def showEvent(self, event):
        super().showEvent(event)
        self.pin_input.setFocus()
        
    def update_status(self, msg):
        self.status.setText(msg)
        
    def check_pin(self):
        entered = self.pin_input.text()
        if entered == self.correct_pin:
            self.unlock_success()
        else:
            self.status.setText("AUTHORIZATION FAILED - INCORRECT PIN")
            self.status.setStyleSheet("color: #ff003c; font-size: 18px; font-weight: bold; letter-spacing: 2px; margin-bottom: 20px;")
            self.pin_input.clear()
            
    def unlock_success(self):
        self.unlocking = True
        self.status.setText("NEXUS CORE ACCESSED - WELCOME")
        self.status.setStyleSheet("color: #00ff9d; font-size: 20px; font-weight: bold; letter-spacing: 4px; margin-bottom: 20px;")
        
        self.title.setStyleSheet("color: #00ff9d; font-size: 80px; font-weight: 900; letter-spacing: 20px;")
        self.subtitle.setStyleSheet("color: #00ff9d; font-size: 22px; font-family: 'Segoe UI', Rajdhani; letter-spacing: 8px; margin-bottom: 50px;")
        
        self.pin_input.setStyleSheet("background: rgba(0, 255, 150, 0.2); color: #00ff9d; font-size: 70px; letter-spacing: 50px; border: 2px solid #00ff9d; border-radius: 12px; padding: 15px 15px 15px 65px;")
        
        # Delay emit slightly for cool visual transition effect
        QTimer.singleShot(1500, self.emit_unlocked)
        
    def emit_unlocked(self):
        self.unlocked.emit()
        self.close()

    def closeEvent(self, event):
        self.timer.stop()
        super().closeEvent(event)
