import cv2
import base64
import time
from logs.logger import logger

class WebcamReader:
    @staticmethod
    def capture_frame() -> str:
        """
        Briefly turns on the webcam, captures a single frame, turns it off, 
        and returns the frame as a base64 Data URI suitable for OpenAI.
        """
        logger.info("WebcamReader: Initializing webcam...")
        # Start camera (0 is default webcam)
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            logger.error("WebcamReader: Could not open webcam.")
            return "Error: Could not open webcam."
            
        try:
            # Let the camera sensor warm up / auto-focus briefly
            time.sleep(1.0)
            
            ret, frame = cap.read()
            if not ret:
                logger.error("WebcamReader: Failed to grab frame.")
                return "Error: Failed to grab frame."
                
            # Encode frame to JPEG
            ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
            if not ret:
                logger.error("WebcamReader: Failed to encode frame.")
                return "Error: Failed to encode frame."
                
            # Convert to base64 Data URI
            b64_str = base64.b64encode(buffer).decode('utf-8')
            data_uri = f"data:image/jpeg;base64,{b64_str}"
            logger.info("WebcamReader: Frame captured successfully.")
            return data_uri
            
        except Exception as e:
            logger.error(f"WebcamReader Exception: {e}")
            return f"Error: {e}"
            
        finally:
            # IMPORTANT: Release the camera so the light turns off and it frees the hardware
            cap.release()
            logger.info("WebcamReader: Webcam released.")

webcam_reader = WebcamReader()
