"""
PENTHER PC — Gesture AI Engine & Voice+Gesture Hybrid Coordinator (Phase 4 & 5)
Uses MediaPipe HandLandmarker (Tasks API) + OpenCV + PyAutoGUI with EMA smoothing,
cooldown guards, drag-and-drop state safety, and low-CPU throttling.
"""

import math
import os
import time

import pyautogui
from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QImage

from ui.penther_pc.services import WindowsControlService
from ui.penther_pc.theme import resource_path

pyautogui.FAILSAFE = False


class GestureEngine(QObject):
    frame_ready = Signal(QImage)
    gesture_changed = Signal(str)
    status_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.active = False
        self.paused = False
        self.sensitivity = 1.4
        self.pinch_threshold = 0.045
        self.smoothing = 0.35

        self._cap = None
        self._landmarker = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._process_frame)

        self._screen_w, self._screen_h = pyautogui.size()
        self._smooth_x = self._screen_w / 2.0
        self._smooth_y = self._screen_h / 2.0
        self._last_click_ts = 0.0
        self._last_media_ts = 0.0
        self._last_scroll_y = None
        self._dragging = False

    def start(self) -> tuple[bool, str]:
        if self.active:
            return True, "Gesture AI already running."
        model_path = resource_path(os.path.join("assets", "hand_landmarker.task"))
        if not os.path.exists(model_path):
            return False, "hand_landmarker.task model not found in assets/."

        try:
            import cv2
            import mediapipe as mp
            from mediapipe.tasks import python as mp_python
            from mediapipe.tasks.python import vision

            base_opts = mp_python.BaseOptions(model_asset_path=model_path)
            opts = vision.HandLandmarkerOptions(
                base_options=base_opts,
                num_hands=1,
                min_hand_detection_confidence=0.55,
                min_hand_presence_confidence=0.55,
                min_tracking_confidence=0.55,
            )
            self._landmarker = vision.HandLandmarker.create_from_options(opts)
            cap = cv2.VideoCapture(0)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            if not cap.isOpened():
                self._landmarker.close()
                self._landmarker = None
                return False, "Webcam unavailable or busy."

            self._cap = cap
            self.active = True
            self.paused = False
            self._timer.start(35)
            self.status_changed.emit("ACTIVE (Tracking)")
            return True, "Gesture AI started."
        except Exception as e:
            self.stop()
            return False, f"Gesture init error: {e}"

    def stop(self):
        self._timer.stop()
        if self._dragging:
            try:
                pyautogui.mouseUp()
            except Exception:
                pass
            self._dragging = False
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None
        if self._landmarker is not None:
            try:
                self._landmarker.close()
            except Exception:
                pass
            self._landmarker = None
        self.active = False
        self.paused = False
        self.status_changed.emit("STOPPED")
        self.gesture_changed.emit("NONE")

    def set_paused(self, paused: bool):
        self.paused = paused
        if paused and self._dragging:
            try:
                pyautogui.mouseUp()
            except Exception:
                pass
            self._dragging = False
        self.status_changed.emit("PAUSED" if paused else "ACTIVE (Tracking)")

    def hybrid_click(self):
        """Triggered by Voice ('click here') while cursor is positioned by hand gesture."""
        try:
            pyautogui.click()
            self.gesture_changed.emit("HYBRID VOICE+GESTURE CLICK")
        except Exception:
            pass

    @staticmethod
    def _fingers_up(lm) -> list[bool]:
        # [thumb, index, middle, ring, pinky]
        tips = [4, 8, 12, 16, 20]
        pips = [3, 6, 10, 14, 18]
        up = [abs(lm[4].x - lm[2].x) > 0.04]
        for tip, pip in zip(tips[1:], pips[1:]):
            up.append(lm[tip].y < lm[pip].y)
        return up

    def _process_frame(self):
        if not self.active or self._cap is None or self._landmarker is None:
            return
        import cv2
        import mediapipe as mp

        ok, frame = self._cap.read()
        if not ok:
            return
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        res = self._landmarker.detect(mp_image)

        gesture_label = "NO HAND"
        if res.hand_landmarks:
            lm = res.hand_landmarks[0]
            h, w, _ = rgb.shape
            for pt in lm:
                cv2.circle(rgb, (int(pt.x * w), int(pt.y * h)), 3, (94, 235, 255), -1)

            up = self._fingers_up(lm)
            pinch_dist = math.hypot(lm[4].x - lm[8].x, lm[4].y - lm[8].y)
            now = time.time()

            if all(up):
                gesture_label = "OPEN PALM (PAUSE)"
                if self._dragging:
                    pyautogui.mouseUp()
                    self._dragging = False
                self._last_scroll_y = None
            elif not any(up[1:]):
                gesture_label = "CLOSED FIST (DRAG)"
                if not self.paused:
                    if not self._dragging:
                        pyautogui.mouseDown()
                        self._dragging = True
                    self._move_cursor(lm[9].x, lm[9].y)
            else:
                if self._dragging:
                    pyautogui.mouseUp()
                    self._dragging = False

                if not self.paused:
                    if pinch_dist < self.pinch_threshold and up[1]:
                        gesture_label = "PINCH (LEFT CLICK)"
                        if now - self._last_click_ts > 0.55:
                            pyautogui.click()
                            self._last_click_ts = now
                    elif up[1] and up[2] and up[3] and not up[4]:
                        gesture_label = "3 FINGERS (VOL UP)"
                        if now - self._last_media_ts > 0.45:
                            WindowsControlService.send_media_key(0xAF)
                            self._last_media_ts = now
                    elif up[1] and up[2] and not up[3] and not up[4]:
                        gesture_label = "2 FINGERS (SCROLL)"
                        if self._last_scroll_y is not None:
                            dy = lm[8].y - self._last_scroll_y
                            if abs(dy) > 0.015:
                                pyautogui.scroll(int(-dy * 900))
                        self._last_scroll_y = lm[8].y
                    elif up[1] and not up[2]:
                        gesture_label = "INDEX (CURSOR)"
                        self._last_scroll_y = None
                        self._move_cursor(lm[8].x, lm[8].y)
        else:
            if self._dragging:
                pyautogui.mouseUp()
                self._dragging = False
            self._last_scroll_y = None

        self.gesture_changed.emit(gesture_label)
        qimg = QImage(rgb.data, rgb.shape[1], rgb.shape[0], rgb.shape[1] * 3, QImage.Format_RGB888).copy()
        self.frame_ready.emit(qimg)

    def _move_cursor(self, norm_x: float, norm_y: float):
        # Map center 70% of camera frame to full screen for comfortable reach
        mapped_x = max(0.0, min(1.0, (norm_x - 0.15) / 0.70))
        mapped_y = max(0.0, min(1.0, (norm_y - 0.15) / 0.70))
        target_x = mapped_x * self._screen_w
        target_y = mapped_y * self._screen_h

        alpha = max(0.12, min(0.85, self.smoothing * self.sensitivity * 0.6))
        self._smooth_x += (target_x - self._smooth_x) * alpha
        self._smooth_y += (target_y - self._smooth_y) * alpha
        pyautogui.moveTo(int(self._smooth_x), int(self._smooth_y))
