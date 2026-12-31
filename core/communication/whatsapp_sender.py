from logs.logger import logger


class WhatsAppSender:
    @staticmethod
    def send_message(phone_number: str, message: str, wait_time: int = 15, confirmed: bool = False):
        """Routes WhatsApp sending through ui/penther_pc/whatsapp.py."""
        try:
            from ui.penther_pc import whatsapp as wa
            logger.info(f"[WhatsApp] Routing message for {phone_number} via whatsapp.py...")
            saved = wa.prepare(phone_number, message)
            _, phone = wa.lookup(phone_number)
            if phone or confirmed:
                wa.send()
                return f"{saved} ne message mokli didho chhe."
            return f"{saved} ne message lakhyo chhe. Mokalu?"
        except Exception as e:
            logger.error(f"[WhatsApp] Failed to send message: {e}")
            return str(e)


whatsapp_sender = WhatsAppSender()
