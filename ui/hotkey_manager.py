import keyboard
from PySide6.QtCore import QObject, Signal
from logs.logger import logger

class HotkeySignal(QObject):
    triggered = Signal()
    text_command_triggered = Signal()

class HotkeyManager:
    def __init__(self, window):
        self.window = window
        self.hotkey = "ctrl+alt+u"
        self.text_hotkey = "ctrl+alt+p"
        self.signal = HotkeySignal()
        self.signal.triggered.connect(self.window.show_window)
        self.signal.text_command_triggered.connect(self.window.open_text_command)

    def start(self):
        try:
            keyboard.add_hotkey(self.hotkey, self._on_hotkey)
            keyboard.add_hotkey(self.text_hotkey, self._on_text_hotkey)
            logger.info(f"Registered global hotkeys: {self.hotkey} and {self.text_hotkey}")
        except Exception as e:
            logger.error(f"Failed to register global hotkey: {e}")

    def _on_hotkey(self):
        print("\n" + "="*50)
        print("🌟 WELCOME BACK, BOSS!")
        print("📌 UGI is now awake and ready for your voice commands.")
        print("="*50 + "\n")
        logger.info("Global hotkey triggered! Unhiding window.")
        self.signal.triggered.emit()
        
    def _on_text_hotkey(self):
        print("\n" + "="*50)
        print("⌨️  TEXT COMMAND MODE ACTIVATED")
        print("📌 Ready to receive your typed commands.")
        print("="*50 + "\n")
        logger.info("Text command hotkey triggered!")
        self.signal.text_command_triggered.emit()
