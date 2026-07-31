from plyer import notification
from logs.logger import logger

class DesktopNotifier:
    @staticmethod
    def show(title: str, message: str, timeout: int = 10):
        """Displays a native desktop notification."""
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="UGI AI",
                timeout=timeout
            )
            logger.info(f"[Notifier] Displayed notification: {title}")
            return "Notification displayed successfully."
        except Exception as e:
            logger.error(f"[Notifier] Failed to show notification: {e}")
            return f"Error showing notification: {e}"

notifier = DesktopNotifier()
