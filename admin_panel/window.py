import os
import sys
import webbrowser
from PySide6.QtWidgets import QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QLabel, QPushButton
from PySide6.QtCore import Qt, QUrl

# Try to import WebEngineView, fallback if not available
HAS_WEBENGINE = False
try:
    from PySide6.QtWebEngineWidgets import QWebEngineView
    HAS_WEBENGINE = True
except ImportError:
    try:
        from PyQt6.QtWebEngineWidgets import QWebEngineView
        HAS_WEBENGINE = True
    except ImportError:
        HAS_WEBENGINE = False

from logs.logger import logger

class AdminWindow(QMainWindow):
    """
    Futuristic Admin Panel Window
    Uses QWebEngineView to render the Command Center UI locally
    """
    def __init__(self, port=8000):
        super().__init__()
        self.port = port
        self.setWindowTitle("UGI Command Center - Ultimate Edition")
        
        # Frameless Window for Jarvis feel
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.resize(1280, 720)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Custom Title Bar
        title_bar = QWidget()
        title_bar.setFixedHeight(30)
        title_bar.setStyleSheet("background-color: rgba(10, 15, 30, 0.9); border-bottom: 1px solid rgba(0, 255, 255, 0.2);")
        
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(15, 0, 15, 0)
        
        # Mac OS style buttons (Red, Yellow, Green)
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)
        
        close_btn = QPushButton()
        close_btn.setFixedSize(14, 14)
        close_btn.setStyleSheet("QPushButton { background-color: #ff5f56; border-radius: 7px; } QPushButton:hover { background-color: #e0443e; }")
        close_btn.clicked.connect(self.close)
        
        min_btn = QPushButton()
        min_btn.setFixedSize(14, 14)
        min_btn.setStyleSheet("QPushButton { background-color: #ffbd2e; border-radius: 7px; } QPushButton:hover { background-color: #dea123; }")
        min_btn.clicked.connect(self.showMinimized)
        
        max_btn = QPushButton()
        max_btn.setFixedSize(14, 14)
        max_btn.setStyleSheet("QPushButton { background-color: #27c93f; border-radius: 7px; } QPushButton:hover { background-color: #1da531; }")
        max_btn.clicked.connect(self.toggle_maximize)
        
        btn_layout.addWidget(close_btn)
        btn_layout.addWidget(min_btn)
        btn_layout.addWidget(max_btn)
        
        title_layout.addLayout(btn_layout)
        title_layout.addSpacing(20)
        
        title_label = QLabel("UGI CORE ADMINISTRATION")
        title_label.setStyleSheet("color: #00f3ff; font-family: monospace; font-weight: bold;")
        title_layout.addWidget(title_label)
        
        title_layout.addStretch()
        
        layout.addWidget(title_bar)
        
        # Web Engine View
        if HAS_WEBENGINE:
            import time
            self.browser = QWebEngineView()
            self.browser.setUrl(QUrl(f"http://127.0.0.1:{self.port}/admin?t={int(time.time())}"))
            layout.addWidget(self.browser)
        else:
            fallback_label = QLabel("WebEngine is not installed. Opening in default browser...")
            fallback_label.setStyleSheet("color: white; font-size: 16px;")
            fallback_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(fallback_label)
            
            # Launch in default browser
            webbrowser.open(f"http://127.0.0.1:{self.port}/admin")
            
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.pos().y() < 30:
            self.dragPos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if hasattr(self, 'dragPos'):
            self.move(self.pos() + event.globalPosition().toPoint() - self.dragPos)
            self.dragPos = event.globalPosition().toPoint()
            event.accept()

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def show_window(self):
        self.show()
        self.activateWindow()
