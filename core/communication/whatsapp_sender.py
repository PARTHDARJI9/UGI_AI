import pywhatkit
from logs.logger import logger
import datetime

class WhatsAppSender:
    @staticmethod
    def send_message(phone_number: str, message: str, wait_time: int = 15):
        """Sends a WhatsApp message via pywhatkit (opens Chrome)."""
        try:
            # Send message instantly (well, in 1 minute to satisfy pywhatkit constraints, or using sendwhatmsg_instantly)
            logger.info(f"[WhatsApp] Sending message to {phone_number}...")
            pywhatkit.sendwhatmsg_instantly(
                phone_no=phone_number,
                message=message,
                wait_time=wait_time,
                tab_close=True,
                close_time=5
            )
            logger.info("[WhatsApp] Message sent successfully.")
            return "WhatsApp message sent successfully."
        except Exception as e:
            logger.error(f"[WhatsApp] Failed to send message: {e}")
            return f"Error sending WhatsApp: {e}"

whatsapp_sender = WhatsAppSender()
