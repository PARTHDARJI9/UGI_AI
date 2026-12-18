import os
import math
from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QLabel, QWidget
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QPointF
from PySide6.QtGui import QColor, QFont, QPainter, QRadialGradient, QLinearGradient, QPen
from dotenv import load_dotenv

load_dotenv()

class PasswordDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Authorization Required")
        self.setFixedSize(500, 350)
        
        # Frameless and translucent for a modern AI look
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.correct_password = os.getenv("UGI_PASSWORD", "1234")
        self.is_authenticated = False
        
        self.anim_time = 0.0
        
        self.init_ui()
        self.center_on_screen()
        
        # Animation timer for background
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(16)

    def update_animation(self):
        self.anim_time += 0.02
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        w, h = self.width(), self.height()
        
        # Main background (semi-transparent dark)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(5, 10, 15, 240))
        painter.drawRoundedRect(2, 2, w-4, h-4, 15, 15)
        
        # Glowing border
        border_pen = QPen(QColor(0, 210, 255, 120), 2)
        painter.setPen(border_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(2, 2, w-4, h-4, 15, 15)

        # Scanning laser effect
        y_pos = (math.sin(self.anim_time) + 1) / 2 * h
        laser_grad = QLinearGradient(0, y_pos - 20, 0, y_pos + 20)
        laser_grad.setColorAt(0, QColor(0, 210, 255, 0))
        laser_grad.setColorAt(0.5, QColor(0, 210, 255, 40))
        laser_grad.setColorAt(1, QColor(0, 210, 255, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(laser_grad)
        painter.drawRoundedRect(2, int(y_pos - 20), w-4, 40, 15, 15)

        # Animated Grid
        painter.setPen(QPen(QColor(0, 210, 255, 15), 1))
        for i in range(0, w, 25):
            painter.drawLine(i, 0, i, h)
        for i in range(0, h, 25):
            painter.drawLine(0, i, w, i)
            
        painter.end()

    def center_on_screen(self):
        from PySide6.QtGui import QGuiApplication
        screen = QGuiApplication.primaryScreen().geometry()
        size = self.geometry()
        self.move((screen.width() - size.width()) // 2, (screen.height() - size.height()) // 2)
        
    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(40, 40, 40, 40)
        self.layout.setSpacing(20)
        
        # Header layout
        header_layout = QVBoxLayout()
        header_layout.setSpacing(5)
        
        self.title_label = QLabel("SYSTEM LOCKED")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet("color: #00d2ff; font-family: 'Segoe UI'; font-size: 28px; font-weight: 900; letter-spacing: 5px;")
        
        self.subtitle = QLabel("AUTHORIZATION REQUIRED FOR ACCESS")
        self.subtitle.setAlignment(Qt.AlignCenter)
        self.subtitle.setStyleSheet("color: #0088aa; font-family: 'Segoe UI'; font-size: 11px; font-weight: bold; letter-spacing: 2px;")
        
        header_layout.addWidget(self.title_label)
        header_layout.addWidget(self.subtitle)
        
        self.layout.addLayout(header_layout)
        
        self.layout.addStretch(1)
        
        # PIN Input
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setAlignment(Qt.AlignCenter)
        self.password_input.setPlaceholderText("ENTER PASSCODE")
        self.password_input.setMaxLength(16)
        
        # Styling the input to look high-tech
        self.password_input.setStyleSheet('''
            QLineEdit {
                background-color: rgba(0, 30, 40, 150);
                color: #00ffcc;
                border: 2px solid rgba(0, 210, 255, 0.4);
                border-radius: 8px;
                padding: 15px;
                font-size: 24px;
                font-family: 'Courier New', monospace;
                font-weight: bold;
                letter-spacing: 15px;
            }
            QLineEdit:focus {
                border: 2px solid #00d2ff;
                background-color: rgba(0, 50, 70, 180);
            }
        ''')
        self.password_input.returnPressed.connect(self.check_password)
        self.layout.addWidget(self.password_input)
        
        self.layout.addStretch(1)
        
        # Unlock Button
        self.submit_btn = QPushButton("INITIATE UNLOCK")
        self.submit_btn.setCursor(Qt.PointingHandCursor)
        self.submit_btn.setStyleSheet('''
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #005577, stop:1 #0088aa);
                color: white;
                font-weight: bold;
                font-size: 14px;
                font-family: 'Segoe UI';
                letter-spacing: 2px;
                border: 1px solid #00d2ff;
                border-radius: 8px;
                padding: 12px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #007799, stop:1 #00aabb);
                border: 1px solid #ffffff;
            }
            QPushButton:pressed {
                background: #00d2ff;
                color: black;
            }
        ''')
        self.submit_btn.clicked.connect(self.check_password)
        self.layout.addWidget(self.submit_btn)

    def check_password(self):
        if self.password_input.text() == self.correct_password:
            self.is_authenticated = True
            self.title_label.setText("ACCESS GRANTED")
            self.title_label.setStyleSheet("color: #00ffaa; font-family: 'Segoe UI'; font-size: 28px; font-weight: 900; letter-spacing: 5px;")
            self.password_input.setStyleSheet("background-color: rgba(0, 255, 170, 0.2); color: #00ffaa; border: 2px solid #00ffaa; border-radius: 8px; padding: 15px; font-size: 24px; font-family: 'Courier New', monospace; font-weight: bold; letter-spacing: 15px;")
            
            # Delay closing to show success
            QTimer.singleShot(800, self.accept)
        else:
            self.password_input.setStyleSheet('''
                QLineEdit {
                    background-color: rgba(255, 0, 50, 0.15);
                    color: #ff3366;
                    border: 2px solid #ff3366;
                    border-radius: 8px;
                    padding: 15px;
                    font-size: 24px;
                    font-family: 'Courier New', monospace;
                    font-weight: bold;
                    letter-spacing: 15px;
                }
            ''')
            self.password_input.clear()
            self.title_label.setText("ACCESS DENIED")
            self.title_label.setStyleSheet("color: #ff3366; font-family: 'Segoe UI'; font-size: 28px; font-weight: 900; letter-spacing: 5px;")
            
            # Reset after 1.5s
            QTimer.singleShot(1500, self.reset_ui)
            
            # Shake window effect
            self.shake_window()
            
    def reset_ui(self):
        self.title_label.setText("SYSTEM LOCKED")
        self.title_label.setStyleSheet("color: #00d2ff; font-family: 'Segoe UI'; font-size: 28px; font-weight: 900; letter-spacing: 5px;")
        self.password_input.setStyleSheet('''
            QLineEdit {
                background-color: rgba(0, 30, 40, 150);
                color: #00ffcc;
                border: 2px solid rgba(0, 210, 255, 0.4);
                border-radius: 8px;
                padding: 15px;
                font-size: 24px;
                font-family: 'Courier New', monospace;
                font-weight: bold;
                letter-spacing: 15px;
            }
            QLineEdit:focus {
                border: 2px solid #00d2ff;
                background-color: rgba(0, 50, 70, 180);
            }
        ''')

    def shake_window(self):
        self.shake_anim = QPropertyAnimation(self, b"pos")
        self.shake_anim.setDuration(400)
        
        current_pos = self.pos()
        
        self.shake_anim.setStartValue(current_pos)
        self.shake_anim.setKeyValueAt(0.1, current_pos + QPointF(10, 0).toPoint())
        self.shake_anim.setKeyValueAt(0.2, current_pos + QPointF(-10, 0).toPoint())
        self.shake_anim.setKeyValueAt(0.3, current_pos + QPointF(8, 0).toPoint())
        self.shake_anim.setKeyValueAt(0.4, current_pos + QPointF(-8, 0).toPoint())
        self.shake_anim.setKeyValueAt(0.5, current_pos + QPointF(6, 0).toPoint())
        self.shake_anim.setKeyValueAt(0.6, current_pos + QPointF(-6, 0).toPoint())
        self.shake_anim.setKeyValueAt(0.7, current_pos + QPointF(4, 0).toPoint())
        self.shake_anim.setKeyValueAt(0.8, current_pos + QPointF(-4, 0).toPoint())
        self.shake_anim.setKeyValueAt(0.9, current_pos + QPointF(2, 0).toPoint())
        self.shake_anim.setEndValue(current_pos)
        
        self.shake_anim.start()

    def closeEvent(self, event):
        self.timer.stop()
        super().closeEvent(event)
