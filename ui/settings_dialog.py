import os
from PySide6.QtWidgets import QDialog, QVBoxLayout, QCheckBox, QPushButton, QLabel, QHBoxLayout
from PySide6.QtCore import Qt
from dotenv import set_key
from config.settings import settings, env_path
from logs.logger import logger

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("UGI AI - Feature Settings")
        self.setFixedSize(300, 350)
        self.setStyleSheet("""
            QDialog {
                background-color: #1a1a1a;
                color: #ffffff;
            }
            QLabel {
                font-family: 'Segoe UI';
                font-size: 16px;
                font-weight: bold;
                color: #00d2ff;
                margin-bottom: 10px;
            }
            QCheckBox {
                font-family: 'Segoe UI';
                font-size: 14px;
                color: #e0e0e0;
                spacing: 10px;
                padding: 5px;
            }
            QCheckBox::indicator {
                width: 40px;
                height: 20px;
                border-radius: 10px;
                background-color: #333;
            }
            QCheckBox::indicator:checked {
                background-color: #00d2ff;
            }
            QPushButton {
                background-color: #00d2ff;
                color: #000;
                font-family: 'Segoe UI';
                font-size: 14px;
                font-weight: bold;
                border-radius: 5px;
                padding: 8px 15px;
            }
            QPushButton:hover {
                background-color: #3a7bd5;
                color: #fff;
            }
        """)

        layout = QVBoxLayout(self)
        
        title = QLabel("⚙️ Feature Configuration")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # Checkboxes
        self.cb_vision = QCheckBox("👁️ Enable Vision (Screen/Webcam)")
        self.cb_vision.setChecked(settings.ENABLE_VISION)
        
        self.cb_voice_bio = QCheckBox("🗣️ Enable Voice Biometrics")
        self.cb_voice_bio.setChecked(settings.ENABLE_VOICE_BIOMETRICS)
        
        self.cb_face_auth = QCheckBox("👤 Enable Face Auth")
        self.cb_face_auth.setChecked(settings.ENABLE_FACE_AUTH)
        
        self.cb_ghosting = QCheckBox("👻 Enable Ghosting (Automation)")
        self.cb_ghosting.setChecked(settings.ENABLE_GHOSTING)
        
        self.cb_always_on = QCheckBox("🎙️ Enable Always-on Listening")
        self.cb_always_on.setChecked(settings.ENABLE_ALWAYS_ON)

        layout.addWidget(self.cb_vision)
        layout.addWidget(self.cb_voice_bio)
        layout.addWidget(self.cb_face_auth)
        layout.addWidget(self.cb_ghosting)
        layout.addWidget(self.cb_always_on)
        
        layout.addStretch()

        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Save && Restart Needed")
        self.save_btn.clicked.connect(self.save_settings)
        btn_layout.addWidget(self.save_btn)
        
        layout.addLayout(btn_layout)

    def save_settings(self):
        # Update settings in memory
        settings.ENABLE_VISION = self.cb_vision.isChecked()
        settings.ENABLE_VOICE_BIOMETRICS = self.cb_voice_bio.isChecked()
        settings.ENABLE_FACE_AUTH = self.cb_face_auth.isChecked()
        settings.ENABLE_GHOSTING = self.cb_ghosting.isChecked()
        settings.ENABLE_ALWAYS_ON = self.cb_always_on.isChecked()

        # Update .env
        set_key(env_path, "ENABLE_VISION", str(settings.ENABLE_VISION))
        set_key(env_path, "ENABLE_VOICE_BIOMETRICS", str(settings.ENABLE_VOICE_BIOMETRICS))
        set_key(env_path, "ENABLE_FACE_AUTH", str(settings.ENABLE_FACE_AUTH))
        set_key(env_path, "ENABLE_GHOSTING", str(settings.ENABLE_GHOSTING))
        set_key(env_path, "ENABLE_ALWAYS_ON", str(settings.ENABLE_ALWAYS_ON))
        
        logger.info("Settings updated via Settings Panel.")
        self.accept()
