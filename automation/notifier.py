import os
import requests
from logs.logger import logger
from dotenv import load_dotenv

load_dotenv()

NTFY_TOPIC = os.getenv("NTFY_TOPIC", "ugi_nexus_alert_001")

class Notifier:
    @staticmethod
    def send_alert(title: str, message: str, priority: str = "default", tags: str = ""):
        """
        Sends a push notification to the user's mobile device via ntfy.sh.
        Priority: 1 (min) to 5 (max)
        Tags: e.g. "warning,skull"
        """
        if not NTFY_TOPIC:
            return
            
        try:
            headers = {
                "Title": title,
                "Priority": priority,
                "Tags": tags
            }
            response = requests.post(
                f"https://ntfy.sh/{NTFY_TOPIC}",
                data=message.encode(encoding='utf-8'),
                headers=headers,
                timeout=5
            )
            if response.status_code == 200:
                logger.info(f"Mobile alert sent successfully: {title}")
            else:
                logger.warning(f"Failed to send mobile alert: {response.status_code}")
        except Exception as e:
            logger.error(f"Error sending mobile alert: {e}")
