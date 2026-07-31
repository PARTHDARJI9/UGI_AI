import requests
from logs.logger import logger

class WebhookManager:
    @staticmethod
    def send_webhook(url: str, payload: dict, headers: dict = None):
        """Sends a JSON POST request to a given webhook URL."""
        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=10)
            resp.raise_for_status()
            logger.info(f"[Webhook] Successfully sent to {url}")
            return f"Webhook sent successfully. Response: {resp.status_code}"
        except Exception as e:
            logger.error(f"[Webhook] Failed to send webhook: {e}")
            return f"Error sending webhook: {e}"

webhook_manager = WebhookManager()
