from logs.logger import logger

class ScreenReader:
    def __init__(self):
        # We lazy load the reader to save memory
        self.reader = None

    def _init_reader(self):
        if not self.reader:
            import os
            base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            model_dir = os.path.join(base_dir, ".cache", "easyocr")
            self.reader = easyocr.Reader(['en', 'hi'], model_storage_directory=model_dir) # English + Hindi stored on F: Drive
            logger.info("EasyOCR initialized.")


    def analyze_screen(self) -> str:
        self._init_reader()
        try:
            import mss
            import cv2
            import numpy as np
            with mss.mss() as sct:
                # Grab the primary monitor screen
                monitor = sct.monitors[1]
                sct_img = sct.grab(monitor)
                
                # Convert to numpy array
                img = np.array(sct_img)
                # mss returns BGRA, convert to BGR
                img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

                results = self.reader.readtext(img, detail=0)
                text = " ".join(results)
                
                # Truncate if too long
                if len(text) > 3000:
                    text = text[:3000] + "..."
                    
                return text if text else "Nothing readable on screen."
        except Exception as e:
            logger.error(f"Failed to read screen: {e}")
            return f"Error: {e}"
            
    def capture_screen_b64(self) -> str:
        """Captures the screen and returns it as a base64 encoded string for Vision Models."""
        try:
            import mss
            import cv2
            import numpy as np
            import base64
            with mss.mss() as sct:
                monitor = sct.monitors[1]
                sct_img = sct.grab(monitor)
                img = np.array(sct_img)
                img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
                
                # Compress image to save token bandwidth
                scale_percent = 50 
                width = int(img.shape[1] * scale_percent / 100)
                height = int(img.shape[0] * scale_percent / 100)
                dim = (width, height)
                resized = cv2.resize(img, dim, interpolation=cv2.INTER_AREA)
                
                _, buffer = cv2.imencode('.jpg', resized, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                img_b64 = base64.b64encode(buffer).decode('utf-8')
                return f"data:image/jpeg;base64,{img_b64}"
        except Exception as e:
            logger.error(f"Failed to capture screen b64: {e}")
            return f"Error: {e}"

    def find_text_coordinates(self, target_text: str) -> tuple:
        """Returns the (x, y) center coordinates of the target text on the screen, or None if not found."""
        self._init_reader()
        try:
            import mss
            import cv2
            import numpy as np
            with mss.mss() as sct:
                monitor = sct.monitors[1]
                sct_img = sct.grab(monitor)
                img = np.array(sct_img)
                img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

                # detail=1 gives us bounding boxes
                results = self.reader.readtext(img, detail=1)
                
                target_lower = target_text.lower()
                
                for bbox, text, conf in results:
                    if target_lower in text.lower():
                        # bbox is [[tl_x, tl_y], [tr_x, tr_y], [br_x, br_y], [bl_x, bl_y]]
                        top_left = bbox[0]
                        bottom_right = bbox[2]
                        center_x = int((top_left[0] + bottom_right[0]) / 2)
                        center_y = int((top_left[1] + bottom_right[1]) / 2)
                        
                        return (center_x + monitor["left"], center_y + monitor["top"])
                        
                return None
        except Exception as e:
            logger.error(f"Failed to find text coordinates: {e}")
            return None

screen_reader = ScreenReader()
