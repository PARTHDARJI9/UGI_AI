import os
import sys
import ctypes
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel
from PySide6.QtCore import Qt, Signal, QSize, QTimer
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QPixmap, QPainterPath, QGuiApplication, QRegion
)


STATE_STYLES = {
    "IDLE": ("Ready", "#22C55E"),
    "LISTENING": ("Listening", "#06B6D4"),
    "WAKE_DETECTED": ("Listening", "#06B6D4"),
    "HEARD": ("Heard", "#F59E0B"),
    "PROCESSING": ("Thinking", "#F59E0B"),
    "THINKING": ("Thinking", "#A855F7"),
    "EXECUTING": ("Running", "#3B82F6"),
    "SPEAKING": ("Speaking", "#EC4899"),
    "ERROR": ("Error", "#EF4444"),
}


class DynamicIslandWidget(QWidget):
    """
    MacBook Notch-style Dynamic Island docked at top-center (y = 0).
    Uses solid HWND + QRegion setMask + Win32 HWND_TOPMOST so Windows hit-testing
    and clicks ALWAYS hit the Dynamic Island and restore the Command Center.
    """
    restore_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(214, 30)
        self.setWindowFlags(
            Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip("Click to open UGI Command Center")
        self.setStyleSheet("background-color: #0A0C10;")

        self._state = "IDLE"
        self._hovered = False

        # Keepalive timer to keep UGI Dynamic Island above any competing Dynamic Island
        self._topmost_timer = QTimer(self)
        self._topmost_timer.timeout.connect(self._keep_above_other_islands)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 2, 14, 4)
        layout.setSpacing(8)

        # 3D Cloud App Icon
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(18, 18)
        self.icon_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        icon_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets",
            "ugi_logo.png",
        )
        if os.path.exists(icon_path):
            pix = QPixmap(icon_path).scaled(
                18, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.icon_label.setPixmap(pix)
        layout.addWidget(self.icon_label)

        # Title
        self.title_label = QLabel("UGI AI")
        self.title_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.title_label.setStyleSheet(
            "color: #F8FAFC; font-weight: 700; font-size: 11px; background: transparent;"
        )
        layout.addWidget(self.title_label)

        # Live State Badge
        self.status_label = QLabel("● Ready")
        self.status_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.status_label.setStyleSheet(
            "color: #22C55E; font-weight: 600; font-size: 10.5px; background: transparent;"
        )
        layout.addWidget(self.status_label)

        layout.addStretch(1)

        # Expand hint
        self.expand_label = QLabel("↗")
        self.expand_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.expand_label.setStyleSheet(
            "color: #94A3B8; font-weight: 700; font-size: 11px; background: transparent;"
        )
        layout.addWidget(self.expand_label)

        self._apply_notch_mask()

    def _notch_path(self) -> QPainterPath:
        w = float(self.width())
        h = float(self.height())
        r = 14.0
        path = QPainterPath()
        path.moveTo(0.0, 0.0)
        path.lineTo(w, 0.0)
        path.lineTo(w, h - r)
        path.quadTo(w, h, w - r, h)
        path.lineTo(r, h)
        path.quadTo(0.0, h, 0.0, h - r)
        path.closeSubpath()
        return path

    def _apply_notch_mask(self):
        poly = self._notch_path().toFillPolygon().toPolygon()
        self.setMask(QRegion(poly))

    def position_top_center(self):
        screen = QGuiApplication.primaryScreen() or self.screen()
        if screen:
            geo = screen.geometry()
            x = geo.center().x() - (self.width() // 2)
            self.move(x, geo.top())

    def _apply_win32_topmost_tool(self):
        if sys.platform != "win32":
            return
        try:
            hwnd = int(self.winId())
            GWL_EXSTYLE = -20
            WS_EX_TOOLWINDOW = 0x00000080
            WS_EX_TOPMOST = 0x00000008
            WS_EX_APPWINDOW = 0x00040000
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style | WS_EX_TOOLWINDOW | WS_EX_TOPMOST) & ~WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            HWND_TOPMOST = -1
            SWP_NOMOVE = 0x0002
            SWP_NOSIZE = 0x0001
            SWP_SHOWWINDOW = 0x0040
            ctypes.windll.user32.SetWindowPos(
                hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW
            )
        except Exception:
            pass

    def _keep_above_other_islands(self):
        if sys.platform != "win32" or not self.isVisible():
            return
        try:
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            my_hwnd = int(self.winId())
            my_rect = wintypes.RECT()
            if not user32.GetWindowRect(my_hwnd, ctypes.byref(my_rect)):
                return

            HWND_TOPMOST = -1
            SWP_NOMOVE = 0x0002
            SWP_NOSIZE = 0x0001
            SWP_NOACTIVATE = 0x0010

            # Push any overlapping non-shell window immediately behind our Dynamic Island
            skip_classes = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW", "ForegroundStaging"}
            GW_HWNDPREV = 3
            prev_hwnd = user32.GetWindow(my_hwnd, GW_HWNDPREV)
            checked = 0
            while prev_hwnd and checked < 25:
                checked += 1
                next_prev = user32.GetWindow(prev_hwnd, GW_HWNDPREV)
                if user32.IsWindowVisible(prev_hwnd):
                    r = wintypes.RECT()
                    if user32.GetWindowRect(prev_hwnd, ctypes.byref(r)):
                        overlaps = not (
                            r.right <= my_rect.left
                            or r.left >= my_rect.right
                            or r.bottom <= my_rect.top
                            or r.top >= my_rect.bottom
                        )
                        if overlaps:
                            cls_buf = ctypes.create_unicode_buffer(64)
                            user32.GetClassNameW(prev_hwnd, cls_buf, 64)
                            if cls_buf.value not in skip_classes:
                                # Place overlapping window directly behind my_hwnd
                                user32.SetWindowPos(
                                    prev_hwnd, my_hwnd, 0, 0, 0, 0,
                                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
                                )
                prev_hwnd = next_prev

            # Ensure our Dynamic Island remains TOPMOST
            user32.SetWindowPos(
                my_hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
            )
        except Exception:
            pass

    def show_island(self):
        self._apply_notch_mask()
        self.position_top_center()
        self.show()
        self._apply_win32_topmost_tool()
        self._keep_above_other_islands()
        self.raise_()
        if not self._topmost_timer.isActive():
            self._topmost_timer.start(400)

    def hide_island(self):
        if self._topmost_timer.isActive():
            self._topmost_timer.stop()
        self.hide()

    def set_state(self, state_name: str):
        self._state = str(state_name).upper()
        label_text, color = STATE_STYLES.get(self._state, ("Ready", "#22C55E"))
        self.status_label.setText(f"● {label_text}")
        self.status_label.setStyleSheet(
            f"color: {color}; font-weight: 600; font-size: 10.5px; background: transparent;"
        )
        self.update()

    def enterEvent(self, event):
        self._hovered = True
        self.expand_label.setStyleSheet(
            "color: #00F0FF; font-weight: 700; font-size: 11px; background: transparent;"
        )
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.expand_label.setStyleSheet(
            "color: #94A3B8; font-weight: 700; font-size: 11px; background: transparent;"
        )
        self.update()
        super().leaveEvent(event)

    def nativeEvent(self, eventType, message):
        if sys.platform == "win32" and eventType == b"windows_generic_MSG":
            try:
                from ctypes import wintypes
                msg = wintypes.MSG.from_address(int(message))
                if msg.message == 0x0201:  # WM_LBUTTONDOWN
                    self.restore_requested.emit()
            except Exception:
                pass
        return super().nativeEvent(eventType, message)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.restore_requested.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        path = self._notch_path()
        bg = QColor("#0A0C10") if not self._hovered else QColor("#121822")
        border_color = QColor("#00F0FF") if self._hovered else QColor(255, 255, 255, 65)
        painter.fillPath(path, QBrush(bg))
        painter.setPen(QPen(border_color, 1.4))
        painter.drawPath(path)
