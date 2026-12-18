from PySide6.QtWidgets import QDialog, QVBoxLayout, QLineEdit, QLabel
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QGuiApplication, QKeyEvent

class TextCommandDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("UGI AI - Instant Text Command")
        self.setFixedSize(560, 90)
        
        # Frameless and translucent HUD
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        self.command_text = ""
        self.init_ui()
        self.center_on_screen()
        
        # Auto-focus input field immediately
        QTimer.singleShot(50, self.input_field.setFocus)

    def center_on_screen(self):
        screen = QGuiApplication.primaryScreen()
        if screen:
            screen_geo = screen.availableGeometry()
            x = (screen_geo.width() - self.width()) // 2
            y = (screen_geo.height() - self.height()) // 3  # Position slightly above center for HUD look
            self.move(x, y)

    def init_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(12, 12, 12, 12)
        
        self.setStyleSheet("""
            QDialog {
                background-color: rgba(6, 12, 24, 245);
                border: 2px solid #00d2ff;
                border-radius: 16px;
            }
            QLineEdit {
                background-color: rgba(0, 210, 255, 25);
                color: #ffffff;
                border: 1px solid rgba(0, 210, 255, 120);
                border-radius: 10px;
                padding: 10px 16px;
                font-family: 'Segoe UI', Arial;
                font-size: 16px;
                font-weight: bold;
                selection-background-color: #00d2ff;
                selection-color: #000000;
            }
            QLineEdit:focus {
                border: 1.5px solid #00d2ff;
                background-color: rgba(0, 210, 255, 40);
            }
        """)
        
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Type command (e.g. 'chrome', 'open notepad', 'screenshot', 'youtube') & press Enter...")
        self.input_field.setAlignment(Qt.AlignCenter)
        self.input_field.returnPressed.connect(self.submit_command)
        
        self.layout.addWidget(self.input_field)

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key_Escape:
            self.reject()
        else:
            super().keyPressEvent(event)

    def submit_command(self):
        self.command_text = self.input_field.text().strip()
        if self.command_text:
            self.accept()
        else:
            self.reject()
