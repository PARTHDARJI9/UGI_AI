from PySide6.QtWidgets import QWidget, QVBoxLayout
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PySide6.QtCore import Qt, QTimer, QUrl

class DigitalHumanWebEngine(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        self.webview = None
        self.state = "IDLE"
        self.voice_amplitude = 0.0
        
    def _lazy_init_webview(self):
        if self.webview is not None:
            return
            
        from PySide6.QtWebEngineWidgets import QWebEngineView
        from PySide6.QtWebEngineCore import QWebEngineProfile
        
        self.webview = QWebEngineView(self)
        self.webview.page().setBackgroundColor(Qt.transparent)
        self.webview.setAttribute(Qt.WA_OpaquePaintEvent, False)
        self.webview.setStyleSheet("background: transparent; border: none;")
        self.layout.addWidget(self.webview)
        
    def load(self, url: QUrl):
        self._lazy_init_webview()
        self.webview.load(url)
        

        
        # Dummy timer to maintain API compatibility with main_window.py
        self.timer = QTimer(self)
        
    def set_state(self, state_name):
        self.state = state_name
        # The actual state sync happens via UDP in main_window.py
        
    def load_avatar(self):
        # We handle this via UDP in main_window.py
        pass
        
    # @property to handle voice_amplitude setting safely
    @property
    def voice_amplitude(self):
        return self._voice_amplitude
        
    @voice_amplitude.setter
    def voice_amplitude(self, val):
        self._voice_amplitude = val
