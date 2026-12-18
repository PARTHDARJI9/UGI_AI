import ctypes
from ctypes import wintypes
import win32con
from PySide6.QtCore import QObject, Signal, QAbstractNativeEventFilter, QCoreApplication
from logs.logger import logger

class Win32HotkeyEventFilter(QAbstractNativeEventFilter):
    def __init__(self, manager):
        super().__init__()
        self.manager = manager

    def nativeEventFilter(self, eventType, message):
        if eventType == b"windows_generic_MSG" or eventType == b"windows_dispatcher_MSG":
            try:
                msg = ctypes.cast(int(message), ctypes.POINTER(wintypes.MSG)).contents
            except Exception:
                return False, 0
            if msg.message == win32con.WM_HOTKEY:
                if msg.wParam == 1:
                    logger.info("Global hotkey triggered! Unhiding window.")
                    self.manager.signal.triggered.emit()
                    return True, 0
                elif msg.wParam == 2:
                    logger.info("Text command hotkey triggered!")
                    self.manager.signal.text_command_triggered.emit()
                    return True, 0
                elif msg.wParam == 3:
                    logger.info("Global hotkey (F12) triggered! Unhiding window.")
                    self.manager.signal.triggered.emit()
                    return True, 0
        return False, 0

class HotkeySignal(QObject):
    triggered = Signal()
    text_command_triggered = Signal()

class HotkeyManager:
    def __init__(self, window):
        self.window = window
        self.signal = HotkeySignal()
        self.signal.triggered.connect(self.window.show_window)
        self.signal.text_command_triggered.connect(self.window.open_text_command)
        
        self.event_filter = Win32HotkeyEventFilter(self)
        
    def start(self):
        try:
            QCoreApplication.instance().installNativeEventFilter(self.event_filter)
            user32 = ctypes.windll.user32
            
            # Unregister any existing first
            user32.UnregisterHotKey(None, 1)
            user32.UnregisterHotKey(None, 2)
            user32.UnregisterHotKey(None, 3)
            
            # Ctrl+Alt+U
            success1 = user32.RegisterHotKey(None, 1, win32con.MOD_CONTROL | win32con.MOD_ALT, 0x55)
            # Ctrl+Alt+P for text command
            success2 = user32.RegisterHotKey(None, 2, win32con.MOD_CONTROL | win32con.MOD_ALT, 0x50)
            # F12 as a backup
            success3 = user32.RegisterHotKey(None, 3, 0, 0x7B)
            
            if success1 or success3:
                logger.info("Successfully registered Native Windows Hotkeys: Ctrl+Alt+U, Ctrl+Alt+P, and F12")
            else:
                logger.error("Failed to register Native Windows Hotkey. Maybe another app is using it?")
                
        except Exception as e:
            logger.error(f"Error setting up native hotkey: {e}")
