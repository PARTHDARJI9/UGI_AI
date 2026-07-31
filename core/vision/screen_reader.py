from logs.logger import logger

class ScreenReader:
    def __init__(self):
        # We lazy load the reader to save memory
        self.reader = None

    def _init_reader(self):
        if not self.reader:
            import easyocr
            from logs.logger import logger
            logger.info("Initializing EasyOCR...")
            self.reader = easyocr.Reader(['en', 'hi']) # English + Hindi since Gujarati is not fully supported by EasyOCR yet natively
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
