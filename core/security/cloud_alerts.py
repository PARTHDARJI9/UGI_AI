import requests
from core.config import settings
from logs.logger import logger

def send_security_alert(title: str, message: str, level: str = "critical"):
    """
    Sends a security alert to the Cloud dashboard.
    level can be: info, warning, critical
    """
    url = settings.get("UGI_CLOUD_URL", "")
    token = settings.get("UGI_CLOUD_TOKEN", "")
    
    if not url or not token or "your_laravel_sanctum_token_here" in token:
        logger.warning(f"[CloudAlerts] Alert triggered but cloud not configured. Title: {title}")
        return False
        
    try:
        response = requests.post(
            f"{url}/api/v1/alerts",
            json={
                "title": title,
                "message": message,
                "level": level
            },
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
                "Content-Type": "application/json"
            },
            timeout=5
        )
        
        if response.status_code in [200, 201]:
            logger.info(f"[CloudAlerts] Successfully dispatched alert to cloud: {title}")
            return True
        else:
            logger.error(f"[CloudAlerts] Failed to send alert HTTP {response.status_code}: {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"[CloudAlerts] Exception sending alert: {e}")
        return False
