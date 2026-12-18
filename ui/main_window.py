import sys
import os
import math
import random
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel, QPushButton, QMenu, QHBoxLayout, QDialog
from PySide6.QtCore import Qt, QTimer, QPoint, QRectF, QPointF
from PySide6.QtGui import (QColor, QPainter, QRadialGradient, QLinearGradient, 
                           QBrush, QPen, QPixmap, QFont, QAction)

from PySide6.QtCore import Qt, QTimer, QPoint, QRectF, QPointF, Signal
import socket
import json

from ui.digital_human_web import DigitalHumanWebEngine
from ui.holographic_orb import HolographicOrb
class MainWindow(QMainWindow):
    """CharacterBehaviorEngine - Realistic Mode"""
    
    state_changed_signal = Signal(object)
    subtitle_signal = Signal(str)
    reload_dh_signal = Signal()
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("UGI AI - Intelligent Desktop Assistant")
        self.setFixedSize(320, 420)
        
        # Setup UDP Sync for Digital Human Web Engine
        self.udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.dh_address = ('127.0.0.1', 8081)
        
        # Frameless and Transparent Window
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # Central Widget
        self.central_widget = QWidget()
        self.central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(self.central_widget)
        
        self.hologram_layer = DigitalHumanWebEngine(self.central_widget)
        self.orb_layer = HolographicOrb(self.central_widget)
        
        self.dashboard_window = None # Will be initialized lazily
        
        self.current_ui_type = "GIRL"
        self.orb_layer.hide()        
        # Top Bar for Close Button (Hidden, using Double Click now)
        self.top_bar = QWidget(self.central_widget)
        self.top_bar.hide()
        
        # Text layer (UI)
        self.text_layer = QWidget(self.central_widget)
        self.text_layer.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.layout = QVBoxLayout(self.text_layer)
        self.layout.setAlignment(Qt.AlignBottom | Qt.AlignHCenter)
        self.layout.setContentsMargins(0, 0, 0, 25)
        
        self.status_label = QLabel("SYSTEM READY")
        # Premium AI assistant styling
        self.status_label.setStyleSheet("color: #ffffff; font-family: 'Segoe UI', Arial; font-size: 12px; font-weight: 800; letter-spacing: 1px; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0,210,255,180), stop:1 rgba(58,123,213,180)); padding: 6px 16px; border-radius: 14px; border: 1px solid rgba(255,255,255,50);")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.layout.addWidget(self.status_label)
        
        self.subtitle_label = QLabel("")
        self.subtitle_label.setStyleSheet("color: #e0f7fa; font-family: 'Segoe UI'; font-size: 14px; background: rgba(0,10,20,200); padding: 8px 12px; border-radius: 10px; border: 1px solid rgba(0,210,255,60);")
        self.subtitle_label.setAlignment(Qt.AlignCenter)
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.hide()
        self.layout.addWidget(self.subtitle_label)
        
        self.apply_styles()
        
        # Audio Simulator
        self.voice_animator = QTimer(self)
        self.voice_animator.timeout.connect(self.update_voice_sync)
        self.current_state = "IDLE"
        
        # Security Lock (unlocked by default for instant local execution)
        self.is_locked = False
        
        # Thread-safe state changes
        self.state_changed_signal.connect(self._handle_state_changed, Qt.QueuedConnection)
        self.subtitle_signal.connect(self._safe_set_subtitle, Qt.QueuedConnection)
        self.reload_dh_signal.connect(self._do_reload_dh, Qt.QueuedConnection)
        
        # Fallback removed to prevent avatar flicker
        # QTimer.singleShot(20000, self._do_reload_dh)
        
    def _init_dashboard(self):
        if not self.dashboard_window:
            from ui.dashboard_window import DashboardWindow
            pm = getattr(self, 'pipeline_manager', None)
            self.dashboard_window = DashboardWindow(pipeline_manager=pm, main_window=self)

    def _do_reload_dh(self):
        from PySide6.QtCore import QUrl
        import time
        print("======== RELOADING DIGITAL HUMAN WEBVIEW ========")
        url = f"http://127.0.0.1:8085/?widget=1&t={int(time.time())}"
        self.hologram_layer.load(QUrl(url))
        
    def _safe_set_subtitle(self, text: str):
        if text:
            self.subtitle_label.setText(text)
            self.subtitle_label.show()
            QTimer.singleShot(10000, self.subtitle_label.hide)
        else:
            self.subtitle_label.hide()

    def request_authentication(self) -> bool:
        if not self.is_locked:
            return True
            
        from ui.password_dialog import PasswordDialog
        dialog = PasswordDialog(self)
        if dialog.exec() == QDialog.Accepted and dialog.is_authenticated:
            self.is_locked = False
            self.status_label.setText("Unlocked")
            return True
            
        return False
        
    def open_text_command(self):
        from ui.text_command_dialog import TextCommandDialog
        dialog = TextCommandDialog(self)
        
        if dialog.exec() == QDialog.Accepted and dialog.command_text:
            if hasattr(self, 'pipeline_manager') and self.pipeline_manager:
                self.pipeline_manager.process_text_command(dialog.command_text)

    def safe_close(self):
        print("\n" + "="*50)
        print("🛑 UGI AI - SHUTTING DOWN")
        print("📌 ACTION: Tame UGI ne close karyu chhe.")
        print("👋 See you next time!")
        print("="*50 + "\n")
        QApplication.quit()
        
    def show_context_menu(self, pos):
        context_menu = QMenu(self)
        
        talk_action = context_menu.addAction("🎤 Talk to UGI")
        
        if self.current_ui_type == "GIRL":
            switch_text = "🔄 Switch to Orb Interface"
            switch_dash = "🖥️ Open Command Center"
        elif self.current_ui_type == "ORB":
            switch_text = "🔄 Switch to Girl Avatar"
            switch_dash = "🖥️ Open Command Center"
        else: # DASHBOARD
            switch_text = "🔄 Switch to Girl Avatar"
            switch_dash = "🔄 Switch to Orb Interface"
            
        switch_interface_action = context_menu.addAction(switch_text)
        switch_dash_action = context_menu.addAction(switch_dash)
        
        change_avatar_action = context_menu.addAction("🖼️ Change Avatar")
        if self.current_ui_type != "GIRL":
            change_avatar_action.setEnabled(False)
            
        settings_action = context_menu.addAction("⚙️ Settings")
            
        context_menu.addSeparator()
        exit_action = context_menu.addAction("❌ Exit UGI")
        
        style = "QMenu { background-color: #111; color: white; border: 1px solid #333; "
        style += "border-radius: 8px; padding: 5px; font-family: 'Segoe UI'; font-size: 14px; } "
        style += "QMenu::item { padding: 8px 20px; border-radius: 4px; } "
        style += "QMenu::item:selected { background-color: #444; } "
        style += "QMenu::separator { height: 1px; background: #333; margin: 4px 10px; }"
        context_menu.setStyleSheet(style)
        
        action = context_menu.exec(self.central_widget.mapToGlobal(pos))
        if action == exit_action:
            self.safe_close()
        elif action == talk_action:
            if self.request_authentication():
                if hasattr(self, 'pipeline_manager'):
                    self.pipeline_manager.on_wake_word_detected()
        elif action == change_avatar_action:
            if self.request_authentication():
                self.change_avatar()
        elif action == switch_interface_action:
            if self.request_authentication():
                self.toggle_interface(target="TOGGLE_DEFAULT")
        elif action == switch_dash_action:
            self.open_dashboard()
        elif action == settings_action:
            if self.request_authentication():
                self.open_settings()

    def open_settings(self):
        from ui.settings_dialog import SettingsDialog
        dialog = SettingsDialog(self)
        if self.parent():
            dialog.move(self.parent().geometry().center() - dialog.rect().center())
        dialog.exec()

    def open_dashboard(self):
        """Dedicated method to properly show and focus the UGI Command Center Dashboard."""
        if hasattr(self.hologram_layer, 'timer'):
            self.hologram_layer.timer.stop()
        if hasattr(self.orb_layer, 'timer'):
            self.orb_layer.timer.stop()
        self._init_dashboard()
        if self.dashboard_window:
            self.dashboard_window.show_window()

    def toggle_interface(self, target="TOGGLE_DEFAULT"):
        if target == "DASH_OR_DEFAULT":
            if self.current_ui_type != "DASHBOARD":
                self.current_ui_type = "DASHBOARD"
                self.hologram_layer.hide()
                self.orb_layer.hide()
                
                # Show Dashboard
                self.open_dashboard()
            else:
                # Switch back from dashboard
                if self.dashboard_window:
                    self.dashboard_window.hide()
                self.current_ui_type = "GIRL"
                self.orb_layer.hide()
                self.hologram_layer.show()
                self.show()
                self.status_label.setText("Girl Avatar Active")
            return

        if self.current_ui_type == "GIRL" or self.current_ui_type == "DASHBOARD":
            self.current_ui_type = "ORB"
            self.hologram_layer.hide()
            if self.dashboard_window: self.dashboard_window.hide()
            self.orb_layer.show()
            self.show()
            self.status_label.setText("Orb Interface Active")
        else:
            self.current_ui_type = "GIRL"
            self.orb_layer.hide()
            if self.dashboard_window: self.dashboard_window.hide()
            self.hologram_layer.show()
            self.show()
            self.status_label.setText("Girl Avatar Active")
        
    def resizeEvent(self, event):
        rect = self.rect()
        self.hologram_layer.setGeometry(rect)
        self.orb_layer.setGeometry(rect)
        self.text_layer.setGeometry(rect)
        super().resizeEvent(event)
        
    def show_window(self):
        if self.request_authentication():
            if hasattr(self.hologram_layer, 'timer'):
                self.hologram_layer.timer.start()
            if hasattr(self.orb_layer, 'timer'):
                self.orb_layer.timer.start()
            if self.current_ui_type == "DASHBOARD" and self.dashboard_window:
                self.dashboard_window.show()
                self.dashboard_window.raise_()
                self.dashboard_window.activateWindow()
            else:
                self.show()
                self.raise_()
                self.activateWindow()
        
    def hide_window(self):
        if hasattr(self.hologram_layer, 'timer'):
            self.hologram_layer.timer.stop()
        if hasattr(self.orb_layer, 'timer'):
            self.orb_layer.timer.stop()
        if hasattr(self, 'voice_animator') and hasattr(self.voice_animator, 'stop'):
            self.voice_animator.stop()
        if self.dashboard_window:
            self.dashboard_window.hide()
        self.hide()
        # Lock UGI again when hidden for security
        self.is_locked = True
        self.status_label.setText("Locked")
        
    def apply_styles(self):
        self.central_widget.setStyleSheet("""
            QWidget#CentralWidget {
                background-color: transparent;
                border: none;
            }
        """)
        
    def update_voice_sync(self):
        amp = random.uniform(0.1, 1.0)
        self.hologram_layer.voice_amplitude = amp
        self.orb_layer.voice_amplitude = amp
        
        # Sync with Digital Human Web Server
        try:
            packet = json.dumps({"type": "lip_sync", "amplitude": amp}).encode()
            self.udp_sock.sendto(packet, self.dh_address)
        except:
            pass
        
    def on_state_changed(self, state):
        self.state_changed_signal.emit(state)
        
    def on_persona_changed(self, persona_mode):
        if hasattr(self.orb_layer, 'set_persona'):
            self.orb_layer.set_persona(persona_mode.name)
            
    def _handle_state_changed(self, state):
        from core.pipeline.state_manager import AssistantState
        state_name = "IDLE"
        
        if state == AssistantState.IDLE:
            state_name = "IDLE"
            self.status_label.setText("STANDBY")
            self.status_label.setStyleSheet("color: #ffffff; font-family: 'Segoe UI', Arial; font-size: 12px; font-weight: 800; letter-spacing: 1px; background: rgba(30,30,40,180); padding: 6px 16px; border-radius: 14px; border: 1px solid rgba(255,255,255,30);")
            self.voice_animator.stop()
            self._reset_voice_amp()
            
            if self.current_ui_type != "DASHBOARD" and not self.isHidden():
                self.hide()
        elif state == AssistantState.LISTENING:
            state_name = "LISTENING"
            self.status_label.setText("LISTENING...")
            self.status_label.setStyleSheet("color: #ffffff; font-family: 'Segoe UI', Arial; font-size: 12px; font-weight: 800; letter-spacing: 1px; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0,255,170,180), stop:1 rgba(0,180,100,180)); padding: 6px 16px; border-radius: 14px; border: 1px solid rgba(255,255,255,60);")
            self.subtitle_signal.emit("Listening to command...")
            self.voice_animator.start(80) # Animate orb while listening
            
            if self.current_ui_type != "DASHBOARD" and self.isHidden():
                self.show()
                self.raise_()
        elif state == AssistantState.THINKING:
            state_name = "THINKING"
            self.status_label.setText("ANALYZING...")
            self.status_label.setStyleSheet("color: #ffffff; font-family: 'Segoe UI', Arial; font-size: 12px; font-weight: 800; letter-spacing: 1px; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(255,170,0,180), stop:1 rgba(200,100,0,180)); padding: 6px 16px; border-radius: 14px; border: 1px solid rgba(255,255,255,60);")
            self.voice_animator.stop()
            self._reset_voice_amp()
            
            if self.current_ui_type != "DASHBOARD" and self.isHidden():
                self.show()
                self.raise_()
        elif state == AssistantState.SPEAKING:
            state_name = "SPEAKING"
            self.status_label.setText("SPEAKING")
            self.status_label.setStyleSheet("color: #ffffff; font-family: 'Segoe UI', Arial; font-size: 12px; font-weight: 800; letter-spacing: 1px; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(0,210,255,180), stop:1 rgba(58,123,213,180)); padding: 6px 16px; border-radius: 14px; border: 1px solid rgba(255,255,255,60);")
            self.voice_animator.start(80) 
            
            if self.current_ui_type != "DASHBOARD" and self.isHidden():
                self.show()
                self.raise_()
        elif state == AssistantState.INTERRUPTED:
            state_name = "IDLE"
            self.status_label.setText("INTERRUPTED")
            self.status_label.setStyleSheet("color: #ffffff; font-family: 'Segoe UI', Arial; font-size: 12px; font-weight: 800; letter-spacing: 1px; background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(255,51,51,180), stop:1 rgba(200,0,0,180)); padding: 6px 16px; border-radius: 14px; border: 1px solid rgba(255,255,255,60);")
            self.voice_animator.stop()
            self._reset_voice_amp()
            
        self.current_state = state_name
        self.hologram_layer.set_state(state_name)
        self.orb_layer.set_state(state_name)
        if self.dashboard_window:
            self.dashboard_window.on_state_changed(state)
            
        # Sync state with Digital Human Web Server
        try:
            packet = json.dumps({"type": "state", "state": state_name}).encode()
            self.udp_sock.sendto(packet, self.dh_address)
        except:
            pass
        
    def _reset_voice_amp(self):
        self.hologram_layer.voice_amplitude = 0.0
        self.orb_layer.voice_amplitude = 0.0
        try:
            packet = json.dumps({"type": "lip_sync", "amplitude": 0.0}).encode()
            self.udp_sock.sendto(packet, self.dh_address)
        except:
            pass        
    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.safe_close()
            
    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            self._was_dragged = False
            event.accept()
        elif event.button() == Qt.LeftButton:
            self.hide_window()
            event.accept()

    def change_avatar(self):
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        import shutil
        
        file_path, _ = QFileDialog.getOpenFileName(self, "Select New Avatar", "", "Avatars (*.png *.jpg *.jpeg *.vrm *.glb *.gltf)")
        if file_path:
            # Handle 3D VRM/GLB files
            if file_path.lower().endswith(('.vrm', '.glb', '.gltf')):
                self.status_label.setText("Uploading 3D Avatar...")
                self.status_label.setStyleSheet("color: #ffaa00; font-family: 'Segoe UI'; font-size: 14px; font-weight: bold; background: rgba(0,0,0,150); padding: 4px 10px; border-radius: 12px;")
                QApplication.processEvents()
                
                try:
                    dest = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", os.path.basename(file_path))
                    shutil.copy(file_path, dest)
                    
                    # Broadcast to WebUI
                    packet = json.dumps({"type": "load_avatar", "url": f"/assets/{os.path.basename(file_path)}"}).encode()
                    self.udp_sock.sendto(packet, self.dh_address)
                    
                    self.status_label.setText("3D Avatar Loaded!")
                    self.status_label.setStyleSheet("color: #00ffaa; font-family: 'Segoe UI'; font-size: 14px; font-weight: bold; background: rgba(0,0,0,150); padding: 4px 10px; border-radius: 12px;")
                except Exception as e:
                    print("Error uploading VRM:", e)
                    self.status_label.setText("Error!")
                return
                
            # Handle 2D Image files
            self.status_label.setText("Updating Avatar...")
            self.status_label.setStyleSheet("color: #ffaa00; font-family: 'Segoe UI'; font-size: 14px; font-weight: bold; background: rgba(0,0,0,150); padding: 4px 10px; border-radius: 12px;")
            QApplication.processEvents() # Force UI update
            
            try:
                import shutil
                save_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "avatar_base.png")
                shutil.copy(file_path, save_path)
                
                self.hologram_layer.load_avatar()
                self.status_label.setText("Avatar Updated!")
                self.status_label.setStyleSheet("color: #00ffaa; font-family: 'Segoe UI'; font-size: 14px; font-weight: bold; background: rgba(0,0,0,150); padding: 4px 10px; border-radius: 12px;")
            except ImportError:
                QMessageBox.warning(self, "Missing Library", "Please wait for 'rembg' to finish installing or run: pip install rembg pillow")
                self.status_label.setText("Ready")
            except Exception as e:
                print("Error changing avatar:", e)
                self.status_label.setText("Error!")

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.RightButton:
            self.move(event.globalPos() - self.drag_pos)
            self._was_dragged = True
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.RightButton and not getattr(self, '_was_dragged', False):
            # Show context menu if right clicked without dragging
            self.show_context_menu(event.pos())
        event.accept()
