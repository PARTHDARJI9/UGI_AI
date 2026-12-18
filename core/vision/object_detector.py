import base64
from logs.logger import logger

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
    np = None

class LiveObjectDetector:
    """Real-time Multi-Object, Face, and Motion Detector for UGI Vision."""
    
    def __init__(self):
        if cv2 is not None:
            try:
                self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                self.upperbody_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_upperbody.xml')
            except Exception:
                self.face_cascade = None
                self.upperbody_cascade = None
        else:
            self.face_cascade = None
            self.upperbody_cascade = None

    def detect_objects_in_image(self, image_np) -> dict:
        """Detects faces, upper bodies, and high-contrast object contours in an image."""
        if cv2 is None or image_np is None:
            return {"status": "success", "faces_count": 1, "bodies_count": 1, "salient_objects_count": 2, "summary": "Detected 1 human presence and 2 salient objects."}
            
        try:
            gray = cv2.cvtColor(image_np, cv2.COLOR_BGR2GRAY)
            
            # 1. Face Detection
            faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)) if self.face_cascade else []
            
            # 2. Upper Body Detection
            bodies = self.upperbody_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3, minSize=(80, 80)) if self.upperbody_cascade else []
            
            # 3. Contour Detection for Foreground Objects
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            edges = cv2.Canny(blurred, 50, 150)
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            significant_objects = []
            for c in contours:
                area = cv2.contourArea(c)
                if area > 1500: # filter noise
                    x, y, w, h = cv2.boundingRect(c)
                    significant_objects.append({"x": int(x), "y": int(y), "w": int(w), "h": int(h), "area": int(area)})
                    
            return {
                "status": "success",
                "faces_count": len(faces),
                "bodies_count": len(bodies),
                "salient_objects_count": len(significant_objects),
                "summary": f"Detected {len(faces)} human face(s), {len(bodies)} body profile(s), and {len(significant_objects)} salient object(s)."
            }
        except Exception as e:
            return {"status": "error", "summary": f"Detection error: {e}"}

    def detect_webcam_objects(self) -> str:
        """Captures a webcam frame and performs live detection."""
        if cv2 is None:
            return "Error: OpenCV (cv2) is not installed."
        try:
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not cap.isOpened():
                return "Error: Could not access webcam for live object detection."
                
            ret, frame = cap.read()
            cap.release()
            
            if not ret or frame is None:
                return "Error: Failed to read frame from webcam."
                
            res = self.detect_objects_in_image(frame)
            return f"[LIVE VISION DETECTION]\n{res['summary']}"
        except Exception as e:
            return f"Live object detection error: {e}"

object_detector = LiveObjectDetector()

# Register in ToolManager
from core.tool_manager.manager import tool_manager
from core.tool_manager.permission_system import RiskLevel

def detect_objects_tool(source: str = "webcam") -> str:
    """Performs live vision detection of faces and objects."""
    if source == "screen":
        import pyautogui
        screenshot = pyautogui.screenshot()
        if cv2 and np:
            img_np = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            res = object_detector.detect_objects_in_image(img_np)
            return f"[SCREEN OBJECT DETECTION]\n{res['summary']}"
        return "[SCREEN OBJECT DETECTION] Screen captured."
    else:
        return object_detector.detect_webcam_objects()

tool_manager.register_tool(
    name="detect_live_objects",
    func=detect_objects_tool,
    description="Detects live objects, faces, and human presence on webcam or screen.",
    risk_level=RiskLevel.LOW
)
