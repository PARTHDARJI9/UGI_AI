from PySide6.QtWidgets import QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QAction, QPixmap, QColor
from PySide6.QtCore import QCoreApplication
from startup.windows_startup import enable_auto_start, disable_auto_start

class AdvancedTrayManager:
    def __init__(self, main_window, pipeline_manager):
        self.main_window = main_window
        self.pipeline = pipeline_manager
        
        self.tray_icon = QSystemTrayIcon(self.main_window)
        # Fallback to an internal icon if needed
        import os
        icon_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "realistic_assistant.png")
        if os.path.exists(icon_path):
            self.tray_icon.setIcon(QIcon(icon_path))
        else:
            # Fallback icon
            pixmap = QPixmap(32, 32)
            pixmap.fill(QColor("blue"))
            self.tray_icon.setIcon(QIcon(pixmap))
            
        self.tray_menu = QMenu()
        
        # Status
        self.status_action = QAction("Status: Online", self.main_window)
        self.status_action.setEnabled(False)
        self.tray_menu.addAction(self.status_action)
        self.tray_menu.addSeparator()
        
        # Show/Hide UI
        self.toggle_ui_action = QAction("Show UGI AI", self.main_window)
        self.toggle_ui_action.triggered.connect(self.toggle_ui)
        self.tray_menu.addAction(self.toggle_ui_action)
        
        # Admin Panel
        self.admin_action = QAction("Open Command Center", self.main_window)
        self.admin_action.triggered.connect(self.open_admin_panel)
        self.tray_menu.addAction(self.admin_action)

        
        # Mute Microhpone
        self.mute_action = QAction("Mute Microphone", self.main_window)
        self.mute_action.setCheckable(True)
        self.mute_action.triggered.connect(self.toggle_mute)
        self.tray_menu.addAction(self.mute_action)
        
        # Auto-Start
        self.autostart_action = QAction("Start with Windows", self.main_window)
        self.autostart_action.setCheckable(True)
        self.autostart_action.setChecked(True) # Assume true initially
        self.autostart_action.triggered.connect(self.toggle_autostart)
        self.tray_menu.addAction(self.autostart_action)
        
        self.tray_menu.addSeparator()
        
        # Exit
        self.exit_action = QAction("Quit UGI AI", self.main_window)
        self.exit_action.triggered.connect(self.exit_app)
        self.tray_menu.addAction(self.exit_action)
        
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()
        
    def set_ui_visible(self, visible: bool):
        if visible:
            self.main_window.show_window()
            self.toggle_ui_action.setText("Hide UGI AI")
        else:
            self.main_window.hide_window()
            self.toggle_ui_action.setText("Show UGI AI")
            
    def toggle_ui(self):
        self.set_ui_visible(not self.main_window.isVisible())
            
    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.toggle_ui()
            
    def open_admin_panel(self):
        try:
            from admin_panel.window import AdminWindow
            port = getattr(self, 'api_port', None)
            
            if port is None:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(None, "Command Center Not Ready", "The UGI Core is still initializing. Please wait a few seconds for the systems to come online before opening the Command Center.")
                return
                
            if not hasattr(self, 'admin_window') or self.admin_window is None:
                self.admin_window = AdminWindow(port=port) 
            self.admin_window.show_window()
        except Exception as e:
            from logs.logger import logger
            logger.error(f"Failed to open admin panel: {e}")

            
    def toggle_mute(self, checked):
        if checked:
            self.status_action.setText("Status: Muted (CPU Saved)")
            if hasattr(self.pipeline, 'wakeword'):
                self.pipeline.wakeword.stop()
        else:
            self.status_action.setText("Status: Online")
            if hasattr(self.pipeline, 'wakeword'):
                self.pipeline.wakeword.start_listening(self.pipeline.on_wake_word_detected)
                
    def toggle_autostart(self, checked):
        if checked:
            enable_auto_start()
        else:
            disable_auto_start()
            
    def exit_app(self):
        if hasattr(self.pipeline, 'wakeword'):
            self.pipeline.wakeword.stop()
        QCoreApplication.quit()
