from PySide6.QtWidgets import QDialog, QVBoxLayout, QLineEdit, QLabel
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont

class TextCommandDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Text Command")
        self.setFixedSize(500, 100)
        
        # Frameless and translucent for a modern HUD look
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.command_text = ""
        self.init_ui()
        
    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 15, 15, 15)
        
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(10, 15, 25, 230);
                border: 2px solid #00d2ff;
                border-radius: 15px;
            }
            QLineEdit {
                background-color: rgba(0, 210, 255, 30);
                color: #ffffff;
                border: 1px solid #00d2ff;
                border-radius: 8px;
                padding: 10px;
                font-family: 'Segoe UI';
                font-size: 18px;
                font-weight: bold;
            }
        """)
        
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type your command here and press Enter...")
        self.input_field.setAlignment(Qt.AlignCenter)
        self.input_field.returnPressed.connect(self.submit_command)
        
        self.layout.addWidget(self.input_field)
        
    def submit_command(self):
        self.command_text = self.input_field.text().strip()
        if self.command_text:
            self.accept()
        else:
            self.reject()
