import os
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLineEdit, QPushButton, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from dotenv import load_dotenv

load_dotenv()

class PasswordDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("System Locked")
        self.setFixedSize(300, 150)
        
        # Frameless and translucent for a modern AI look
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # Secret Password from env
        self.correct_password = os.getenv("UGI_PASSWORD", "1234")
        self.is_authenticated = False
        
        self.init_ui()
        self.center_on_screen()

    def center_on_screen(self):
        from PySide6.QtGui import QGuiApplication
        screen = QGuiApplication.primaryScreen().geometry()
        size = self.geometry()
        self.move((screen.width() - size.width()) // 2, (screen.height() - size.height()) // 2)
        
    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 20, 20, 20)
        self.layout.setSpacing(10)
        
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(10, 10, 15, 230);
                border: 2px solid #00d2ff;
                border-radius: 15px;
            }
            QLabel {
                color: #00d2ff;
                font-family: 'Segoe UI';
                font-size: 16px;
                font-weight: bold;
            }
            QLineEdit {
                background-color: rgba(255, 255, 255, 20);
                color: white;
                border: 1px solid #00d2ff;
                border-radius: 5px;
                padding: 5px;
                font-size: 16px;
                text-align: center;
            }
            QPushButton {
                background-color: #00d2ff;
                color: black;
                font-weight: bold;
                border-radius: 5px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #00e5ff;
            }
        """)
        
        self.title_label = QLabel("SYSTEM LOCKED")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.title_label)
        
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setAlignment(Qt.AlignCenter)
        self.password_input.setPlaceholderText("Enter PIN")
        self.password_input.returnPressed.connect(self.check_password)
        self.layout.addWidget(self.password_input)
        
        self.submit_btn = QPushButton("UNLOCK")
        self.submit_btn.clicked.connect(self.check_password)
        self.layout.addWidget(self.submit_btn)
        
    def check_password(self):
        if self.password_input.text() == self.correct_password:
            self.is_authenticated = True
            self.accept()
        else:
            self.password_input.setStyleSheet("border: 1px solid red; background-color: rgba(255,0,0,30); color: white;")
            self.password_input.clear()
            self.title_label.setText("ACCESS DENIED")
            self.title_label.setStyleSheet("color: red;")
